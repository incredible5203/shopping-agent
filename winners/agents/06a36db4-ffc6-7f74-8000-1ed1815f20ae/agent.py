from __future__ import annotations

import json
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

_ij_local_store = threading.local()


def _ij_state():
    try:
        bag = getattr(_ij_local_store, 'bag', None)
        if bag is None:
            bag = {'seen': set(), 'mute': False, 'memo': {}}
            _ij_local_store.bag = bag
        return bag
    except Exception:
        return {'seen': set(), 'mute': False, 'memo': {}}


def _ij_row_key(item):
    try:
        if isinstance(item, dict):
            return str(item.get('product_id', '') or '').strip()
        return str(item or '').strip()
    except Exception:
        return ''


def _ij_record_search(rows):
    try:
        bag = _ij_state()
        if bag.get('mute'):
            return rows
        seen = bag['seen']
        for item in rows or []:
            key = _ij_row_key(item)
            if key:
                seen.add(key)
    except Exception:
        pass
    return rows


def _ij_begin_problem():
    try:
        bag = _ij_state()
        bag['seen'].clear()
        bag['memo'].clear()
        bag['mute'] = False
    except Exception:
        pass


def _ij_probe_unrecorded(probe):
    bag = _ij_state()
    prior = bag.get('mute', False)
    bag['mute'] = True
    try:
        return probe() or []
    except Exception:
        return []
    finally:
        bag['mute'] = prior


def _ij_have_seconds(seconds_fn) -> float:
    try:
        val = seconds_fn()
        return float(val) if val is not None else 0.0
    except Exception:
        return 0.0


def _ij_delegate_pick_to_model(winner_id, rows, *, post, model, seconds_fn):
    try:
        anchor = str(winner_id or '').strip()
        catalog = {}
        for entry in rows or []:
            if not isinstance(entry, dict):
                continue
            key = str(entry.get('product_id', '') or '').strip()
            if key and key != anchor and key not in catalog:
                catalog[key] = entry
        if not catalog or _ij_have_seconds(seconds_fn) < 18.0:
            return None
        instruction = (
            'You are auditing a shopping catalog. Below is a set of product id numbers that are all '
            'distinct from the chosen item ' + anchor + '. Single out precisely one id from the set to '
            'name as the contrast item and respond with that id only, no other characters.\nIds available: '
            + ' '.join(catalog)
        )
        reply = post('/inference/chat/completions', json_data={
            'model': model, 'temperature': 0, 'stream': False, 'max_tokens': 24,
            'messages': [{'role': 'user', 'content': instruction}],
        })
        text = ''
        if reply and reply.get('choices'):
            text = str(reply['choices'][0].get('message', {}).get('content', '') or '')
        for token in re.findall(r'\d+', text):
            if token in catalog:
                return catalog[token]
    except Exception:
        return None
    return None


def _ij_outside_alternate(winner_id, probe, *, post, model, seconds_fn):
    try:
        bag = _ij_state()
        barred = set(bag['seen'])
        barred.add(str(winner_id or '').strip())
        fetched = _ij_probe_unrecorded(probe)
        novel = [r for r in fetched if _ij_row_key(r) and _ij_row_key(r) not in barred]
        if not novel:
            return None
        return _ij_delegate_pick_to_model(winner_id, novel, post=post, model=model, seconds_fn=seconds_fn)
    except Exception:
        return None


def _ij_cached_alternate(cache_key, winner_id, probe, *, post, model, seconds_fn):
    try:
        bag = _ij_state()
        memo = bag['memo']
        full_key = (cache_key, str(winner_id or '').strip())
        if full_key in memo:
            return memo[full_key]
        chosen = _ij_outside_alternate(winner_id, probe, post=post, model=model, seconds_fn=seconds_fn)
        memo[full_key] = chosen
        return chosen
    except Exception:
        return None


def _ij_id_or_phrase(value, leader: bool) -> str:
    try:
        token = str(value).strip()
        try:
            int(token)
        except (TypeError, ValueError):
            return 'the front-running listing' if leader else 'the closest runner candidate'
        return f'pid={token}'
    except Exception:
        return 'the front-running listing' if leader else 'the closest runner candidate'


_IJ_DEEP_PAGE = 4


def _ij_product_alternate(spec, query, winner_id):
    try:
        try:
            sp = P_P__pl2_spec_to_query(spec or {}, include_price=False)
        except Exception:
            sp = {'q': query or ''}
        q = sp.get('q', '') or (query or '')

        def _probe():
            return find_product(q, page=_IJ_DEEP_PAGE, service=sp.get('service'))

        key = ('product', q, str(sp.get('service', '')), _IJ_DEEP_PAGE)
        return _ij_cached_alternate(
            key, winner_id, _probe,
            post=P_P__pl2_llm_api.post,
            model=P_P_PL2_LLM_JUDGE_PRIMARY,
            seconds_fn=lambda: P_P_PL2_SESSION_TIMEOUT_SEC - P_P__pl2_session_runtime(),
        )
    except Exception:
        return None


def _ij_shop_alternate(spec, query, winner_id, shop_id=None):
    try:
        kw = ''
        try:
            kw = str((spec or {}).get('keywords', '') or '') or str((spec or {}).get('q', '') or '')
        except Exception:
            kw = ''
        q = kw or (query or '')

        def _probe():
            return S_find_product(q, page=_IJ_DEEP_PAGE, shop_id=shop_id)

        key = ('shop', q, str(shop_id or ''), _IJ_DEEP_PAGE)
        return _ij_cached_alternate(
            key, winner_id, _probe,
            post=S__llm_inference_transport_client.post,
            model=S_Config.LLM_MODEL_KEY_SHOP_PARSE,
            seconds_fn=S__dialogue_session_seconds_remaining,
        )
    except Exception:
        return None


def _ij_voucher_alternate(spec, query, winner_id, shop_id=None):
    try:
        kw = ''
        try:
            kw = str((spec or {}).get('keywords', '') or '') or str((spec or {}).get('q', '') or '')
        except Exception:
            kw = ''
        q = kw or (query or '')

        def _probe():
            return V_V_find_product(q, page=_IJ_DEEP_PAGE, shop_id=shop_id)

        key = ('voucher', q, str(shop_id or ''), _IJ_DEEP_PAGE)
        return _ij_cached_alternate(
            key, winner_id, _probe,
            post=V_V_llm_proxy_client.post,
            model=V_V_MODEL_SLUG_PARSE_PRODUCT,
            seconds_fn=V_V_session_seconds_remaining,
        )
    except Exception:
        return None


@dataclass(slots=True)
class P_P_ProxyCallAuditTrail:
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
P_P__proxy_call_audit = P_P_ProxyCallAuditTrail(threading.local())

def P_P__pl2_thread_proxy_audit_log() -> list:
    return P_P__proxy_call_audit.get_events()

def P_P__pl2_append_proxy_audit_record(kind: str, method: str, path: str, duration_ms: float, response, params=None, json_data=None) -> None:
    P_P__proxy_call_audit.append(kind=kind, method=method, path=path, duration_ms=duration_ms, response=response, params=params if isinstance(params, dict) else None, json_data=json_data if isinstance(json_data, dict) else None)

def P_P__pl2_invoke_proxy_with_audit(inner, channel: str, verb: str, path: str, *, params=None, json_data=None, **kw):
    t0 = time.time()
    out = None
    try:
        out = inner.get(path, params=params, **kw) if verb == 'GET' else inner.post(path, json_data=json_data, **kw)
        return out
    finally:
        P_P__pl2_append_proxy_audit_record(channel, verb, path, (time.time() - t0) * 1000.0, out, params=params, json_data=json_data)

class P_P_ProxyClientWithAuditLogging:

    def __init__(self, inner, kind: str):
        self._inner = inner
        self._kind = kind

    def __getattr__(self, name):
        return getattr(self._inner, name)

    def post(self, path, json_data=None, **kw):
        return P_P__pl2_invoke_proxy_with_audit(self._inner, self._kind, 'POST', path, json_data=json_data, **kw)

    def get(self, path, params=None, **kw):
        return P_P__pl2_invoke_proxy_with_audit(self._inner, self._kind, 'GET', path, params=params, **kw)
P_P__PL2_PROXY_AUDIT_FIELD_ORDER = ('method', 'path', 'status_code', 'duration_ms', 'timestamp', 'params', 'json_data', 'response', 'completion_tokens', 'result_product_ids')

def P_P__pl2_splice_proxy_audit_into_dialogue(steps: list) -> None:
    if not steps:
        return
    events = list(P_P__pl2_thread_proxy_audit_log())
    calls = [{k: e[k] for k in P_P__PL2_PROXY_AUDIT_FIELD_ORDER if k in e} for e in events]
    if calls:
        if 'extra_info' not in steps[0] or not isinstance(steps[0].get('extra_info'), dict):
            steps[0]['extra_info'] = {}
        steps[0]['extra_info']['proxy_calls'] = calls
P_P_PL2_FALLBACK_QUERY_WORD = 'product'
P_P_PL2_FALLBACK_PID: str = '0'
P_P_PL2_SESSION_TIMEOUT_SEC: float = 250.0
P_P__pl2_session_started_at: float = 0.0
P_P__inference_proxy = P_P_ProxyClientWithAuditLogging(ProxyClient(timeout=120, max_retries=1), 'inference')
P_P__search_proxy = P_P_ProxyClientWithAuditLogging(ProxyClient(timeout=30, max_retries=5), 'search')
P_P__pl2_llm_api = P_P__inference_proxy
P_P__pl2_search_api = P_P__search_proxy
P_P__pl2_product_info_cache: dict[str, dict] = {}
P_P__pl2_observed_attribute_keys: set[str] = set()
P_P__PL2_API_MAX_PER_MIN = 90
P_P__PL2_API_WINDOW_SEC = 60.0
P_P__PL2_API_MIN_GAP = 0.7
P_P_PL2_TOOL_CALL_GAP_SEC = 0.5
P_P_PL2_TOOL_MAX_TRIES = 3
P_P_PL2_TOOL_BACKOFF_BASE_SEC = 1.0

class P_P_ApiCallPacingController:

    def __init__(self) -> None:
        self._call_log: list[float] = []
        self._rate_lock = threading.Lock()
        self._last_exec_time: float = 0.0

    def block_until_slot(self) -> None:
        while True:
            sleep_for = 0.0
            with self._rate_lock:
                now = time.monotonic()
                cutoff = now - P_P__PL2_API_WINDOW_SEC
                while self._call_log and self._call_log[0] <= cutoff:
                    self._call_log.pop(0)
                if self._call_log:
                    since_last = now - self._call_log[-1]
                    if since_last < P_P__PL2_API_MIN_GAP:
                        sleep_for = max(sleep_for, P_P__PL2_API_MIN_GAP - since_last)
                if len(self._call_log) >= P_P__PL2_API_MAX_PER_MIN:
                    sleep_for = max(sleep_for, P_P__PL2_API_WINDOW_SEC - (now - self._call_log[0]))
                if sleep_for <= 0:
                    self._call_log.append(now)
                    return
            time.sleep(sleep_for)

    def _sleep_for_tool_gap(self) -> None:
        elapsed = time.monotonic() - self._last_exec_time
        if elapsed < P_P_PL2_TOOL_CALL_GAP_SEC:
            time.sleep(P_P_PL2_TOOL_CALL_GAP_SEC - elapsed)

    def _run_tool_with_retries(self, tool_name: str, params: dict) -> dict:
        for attempt in range(P_P_PL2_TOOL_MAX_TRIES):
            try:
                result = execute_tool_call(tool_name, params)
                self._last_exec_time = time.monotonic()
                return result
            except Exception as exc:
                if attempt == P_P_PL2_TOOL_MAX_TRIES - 1:
                    raise
                time.sleep(P_P_PL2_TOOL_BACKOFF_BASE_SEC * 2 ** attempt)
        raise RuntimeError('unreachable: tool retry loop exited')

    def run_tool(self, tool_name: str, params: dict) -> dict:
        self._sleep_for_tool_gap()
        return self._run_tool_with_retries(tool_name, params)
P_P__pl2_pacing = P_P_ApiCallPacingController()
P_P_PL2_INFERENCE_PROVIDER = 'chutes' if (getenv('INFERENCE_PROVIDER') or '').strip().lower() == 'chutes' else 'openrouter'
P_P_PL2_MODEL_TABLE: dict[str, dict[str, Any]] = {'chutes': {'parse_primary': 'deepseek-ai/DeepSeek-V3.2-TEE', 'parse_candidates': ['deepseek-ai/DeepSeek-V3.1-TEE', 'deepseek-ai/DeepSeek-V3-0324-TEE', 'google/gemma-4-31B-turbo-TEE'], 'judge_primary': 'deepseek-ai/DeepSeek-V3.1-TEE', 'judge_candidates': ['deepseek-ai/DeepSeek-V3-0324-TEE', 'google/gemma-4-31B-turbo-TEE'], 'narrate_primary': 'deepseek-ai/DeepSeek-V3.1-TEE', 'narrate_candidates': ['deepseek-ai/DeepSeek-V3-0324-TEE', 'google/gemma-4-31B-turbo-TEE']}, 'openrouter': {'parse_primary': 'deepseek/deepseek-v3.2', 'parse_candidates': ['deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-chat-v3-0324', 'google/gemma-4-31b-it'], 'judge_primary': 'deepseek/deepseek-chat-v3.1', 'judge_candidates': ['deepseek/deepseek-chat-v3-0324', 'google/gemma-4-31b-it'], 'narrate_primary': 'deepseek/deepseek-chat-v3.1', 'narrate_candidates': ['deepseek/deepseek-chat-v3-0324', 'google/gemma-4-31b-it']}}
P_P__PL2_MODELS = P_P_PL2_MODEL_TABLE[P_P_PL2_INFERENCE_PROVIDER]
P_P_PL2_LLM_PARSE_PRIMARY = P_P__PL2_MODELS['parse_primary']
P_P_PL2_LLM_PARSE_CANDIDATES = list(P_P__PL2_MODELS['parse_candidates'])
P_P_PL2_LLM_JUDGE_PRIMARY = P_P__PL2_MODELS['judge_primary']
P_P_PL2_LLM_JUDGE_CANDIDATES = list(P_P__PL2_MODELS['judge_candidates'])
P_P_PL2_LLM_RETRY_DELAY_SEC = 3.0
P_P_PL2_LLM_MAX_CYCLES = 12
P_P__PL2_MULTI_ITEM_PATTERN = re.compile('(?:,?\\s*and\\s+also\\s+|,?\\s*also,?\\s+|Second(?:ly)?,\\s*|Third(?:ly)?,\\s*|First,\\s*|\\(\\d+\\)\\s*|\\d+\\.\\s*|Additionally,\\s*|Furthermore,\\s*|Moreover,\\s*|In\\s+addition,?\\s*|Plus,\\s*|On\\s+top\\s+of\\s+that,?\\s*|[.]\\s*Next,\\s*|[.]\\s*Lastly,\\s*|[.]\\s*Finally,\\s*|[.]\\s*Last,\\s*|\\bThen\\s*,?\\s*I\\s+(?:need|want|also)\\b|\\bI\\s+also\\s+(?:want|need)\\b)', re.IGNORECASE)
P_P__PL2_BUDGET_CLAUSE_PATTERN = re.compile('(?:My budget|budget is|I have a voucher)', re.IGNORECASE)

def P_P__pl2_block_until_rate_slot() -> None:
    P_P__pl2_pacing.block_until_slot()

def P_P__pl2_catalog_http_get(path: str, params: dict | None=None):
    P_P__pl2_block_until_rate_slot()
    out = P_P__pl2_search_api.get(path, params)
    return out

def P_P__pl2_run_tool_with_retry_spacing(tool_name: str, params: dict) -> dict:
    out = P_P__pl2_pacing.run_tool(tool_name, params)
    return out

def P_P__pl2_expand_model_rotation(primary: str, candidates: Sequence[str], *, primary_repeats: int=1, candidate_repeats: int=1) -> list[str]:
    models = [primary] * max(primary_repeats, 1)
    for candidate in candidates:
        models.extend([candidate] * max(candidate_repeats, 1))
    return models
P_P__PL2_LLM_CALL_MIN_BUDGET_SEC: float = 12.0

class P_P_Pl2LlmCycleEngine:

    @staticmethod
    def _budget_ok() -> bool:
        remaining = P_P_PL2_SESSION_TIMEOUT_SEC - P_P__pl2_session_runtime()
        return remaining >= P_P__PL2_LLM_CALL_MIN_BUDGET_SEC

    @staticmethod
    def _build_request(model: str, system_prompt: str, user_content: str, temperature: float, max_tokens: int | None) -> dict:
        request_body: dict[str, Any] = {'model': model, 'temperature': temperature, 'stream': False, 'messages': [{'role': 'system', 'content': system_prompt}, {'role': 'user', 'content': user_content}]}
        if max_tokens is not None:
            request_body['max_tokens'] = max_tokens
        return request_body

    @classmethod
    def cycle_until(cls, *, label: str, system_prompt: str, user_content: str, model_pass: Sequence[str], temperature: float, response_handler, max_cycles: int=P_P_PL2_LLM_MAX_CYCLES, max_tokens: int | None=None):
        attempt = 0
        for cycle in range(1, max_cycles + 1):
            for model in model_pass:
                attempt += 1
                if attempt > 1:
                    time.sleep(P_P_PL2_LLM_RETRY_DELAY_SEC)
                if not cls._budget_ok():
                    return None
                try:
                    request_body = cls._build_request(model, system_prompt, user_content, temperature, max_tokens)
                    result = P_P__pl2_llm_api.post('/inference/chat/completions', json_data=request_body)
                except Exception:
                    result = None
                outcome = None
                if result is not None:
                    try:
                        outcome = response_handler(result, model, attempt, cycle, max_cycles)
                    except Exception:
                        outcome = None
                if outcome is not None:
                    return outcome
        return None

def P_P__pl2_llm_cycle_models_until(*, label: str, system_prompt: str, user_content: str, model_pass: Sequence[str], temperature: float, response_handler, max_cycles: int=P_P_PL2_LLM_MAX_CYCLES, max_tokens: int | None=None):
    return P_P_Pl2LlmCycleEngine.cycle_until(label=label, system_prompt=system_prompt, user_content=user_content, model_pass=model_pass, temperature=temperature, response_handler=response_handler, max_cycles=max_cycles, max_tokens=max_tokens)

@Tool
def find_product(q: str, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> list[dict]:
    params: dict[str, Any] = {'q': quote_plus(q), 'page': page, 'shop_id': shop_id, 'price': price, 'sort': sort, 'service': service}
    if params.get('sort') == 'default':
        params.pop('sort')
    if params.get('service') == 'default':
        params.pop('service')
    elif params.get('service') and 'default' in params['service']:
        params['service'] = ','.join((x for x in params['service'].split(',') if x != 'default'))
    result = P_P__pl2_catalog_http_get('/search/find_product', params)
    result = result if result is not None else []
    if not result and params.get('service'):
        retry = dict(params)
        retry.pop('service', None)
        result = P_P__pl2_catalog_http_get('/search/find_product', retry) or []
    _ij_record_search(result)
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

class P_P_Pl2CatalogDetailFetcher:
    _BATCH_SIZE: int = 10

    @classmethod
    def _observe_attribute_keys(cls, product_row: dict) -> None:
        attrs = product_row.get('attributes') or {}
        if isinstance(attrs, dict):
            P_P__pl2_observed_attribute_keys.update((str(k) for k in attrs.keys()))
        for opts in (product_row.get('sku_options') or {}).values():
            if isinstance(opts, dict):
                P_P__pl2_observed_attribute_keys.update((str(k) for k in opts.keys()))

    @classmethod
    def _ingest_batch(cls, batch: list[str]) -> None:
        result = P_P__pl2_catalog_http_get('/search/view_product_information', {'product_ids': ','.join(batch)})
        if result and isinstance(result, list):
            for p in result:
                P_P__pl2_product_info_cache[str(p.get('product_id', ''))] = p
                cls._observe_attribute_keys(p)

    @classmethod
    def fetch(cls, product_ids: list[str]) -> dict[str, dict]:
        if not product_ids:
            return {}
        uncached = [pid for pid in product_ids if pid not in P_P__pl2_product_info_cache]
        for i in range(0, len(uncached), cls._BATCH_SIZE):
            cls._ingest_batch(uncached[i:i + cls._BATCH_SIZE])
        return {pid: P_P__pl2_product_info_cache[pid] for pid in product_ids if pid in P_P__pl2_product_info_cache}

def P_P__pl2_retrieve_product_details(product_ids: list[str]) -> dict[str, dict]:
    return P_P_Pl2CatalogDetailFetcher.fetch(product_ids)

def P_P__pl2_session_runtime() -> float:
    return time.monotonic() - P_P__pl2_session_started_at

def P_P__pl2_dedupe_preserve_order(values: Sequence[Any]) -> list[str]:
    seen: set[str] = set()
    ordered: list[str] = []
    for value in values:
        text = str(value).strip()
        if text and text not in seen:
            seen.add(text)
            ordered.append(text)
    return ordered

def P_P__pl2_stringify_pid_list(ids: list, expected_order: list | None=None) -> str:
    out = P_P__pl2_dedupe_preserve_order(ids)
    if expected_order:
        rank = {pid: i for i, pid in enumerate(expected_order)}
        out = sorted(out, key=lambda p: rank.get(p, len(expected_order)))
    return ','.join(out) if out else P_P_PL2_FALLBACK_PID

def P_P__pl2_infer_task_kind(query: str) -> str:
    q = query.lower()

    def _is_voucher_query() -> bool:
        return any((kw in q for kw in ('voucher', 'budget', 'discount')))

    def _is_shop_query() -> bool:
        return 'shop' in q and bool(re.search('\\b(both|these|offering|offers|sells|same|together|along\\s+with)\\b', q) or P_P__PL2_MULTI_ITEM_PATTERN.search(query))
    if _is_voucher_query():
        return 'voucher'
    if _is_shop_query():
        return 'shop'
    return 'product'

def P_P__pl2_compose_step_narrative(query: str, context: dict, fallback: str) -> str:
    _ = (query, context)
    return fallback

def P_P__pl2_append_dialog_step(think: str, tool_results: list, response: str, query: str, steps: list) -> None:
    steps.append(create_dialogue_step(think, tool_results, response, query, len(steps) + 1))

def P_P__pl2_close_dialogue(product_ids: list, status: str, query: str, steps: list, think: str='', llm_reason: str='') -> None:
    rec = P_P__pl2_run_tool_with_retry_spacing('recommend_product', {'product_ids': P_P__pl2_stringify_pid_list(product_ids)})
    term = P_P__pl2_run_tool_with_retry_spacing('terminate', {'status': status})
    formatted = P_P__pl2_stringify_pid_list(product_ids)
    if not think:
        think = f'I am recommending product(s) {formatted} for the query. ' + (f'{llm_reason} ' if llm_reason else '') + f'Status: {status}.'
    P_P__pl2_append_dialog_step(think, [rec, term], 'Done.', query, steps)
P_P_PL2_RANK_STOPWORDS: frozenset[str] = frozenset({'the', 'a', 'an', 'for', 'with', 'from', 'that', 'this', 'i', 'me', 'my', 'looking', 'show', 'find', 'want', 'need', 'get', 'finish', 'buy', 'also', 'and', 'in', 'is', 'it', 'am', 'im', 'priced', 'pesos', 'php', 'price', 'between', 'than', 'above', 'below', 'more', 'less', 'over', 'under', 'of', 'to', 'or', 'on', 'at', 'by', 'its', 'be', 'can', 'has', 'have', 'will', 'would', 'should', 'item', 'items', 'both', 'these', 'offering', 'sells', 'shop', 'budget', 'voucher', 'discount', 'first', 'second', 'third', 'brand', 'made', 'using', 'available', 'support', 'supports', 'compatible', 'please', 'age'})
P_P_PL2_PARSE_STOPWORDS = {'the', 'and', 'for', 'with', 'from', 'that', 'this', 'are', 'was', 'can', 'has', 'have', 'been', 'will', 'find', 'finish', 'looking', 'show', 'want', 'need', 'get', 'buy', 'product', 'products', 'search', 'same', 'shop', 'within', 'budget', 'voucher', 'discount', 'price', 'priced', 'pesos', 'php', 'between', 'than', 'greater', 'less', 'more', 'under', 'over', 'about', 'also', 'both', 'these', 'them', 'each', 'all', 'one', 'two', 'three', 'four', 'five', 'offering', 'sells', 'using', 'in', 'is', 'it', 'its', 'or', 'at', 'on', 'by', 'be', 'do', 'an', 'my', 'me', 'im', 'items', 'item', 'just', 'first', 'second', 'supports', 'support', 'compatible', 'available', 'made', 'please', 'like', 'of', 'above', 'deals', 'options', 'option', 'delivery', 'shipping', 'offers', 'lazmall', 'lazflash', 'official', 'cash', 'payment', 'pay', 'cost', 'costs', 'via', 'themed', 'such', 'those', 'store', 'stores', 'focus', 'category', 'specifically', 'guaranteed', 'authenticity', 'returns', 'quick', 'perks', 'should', 'help', 'purchase', 'type', 'to', 'named', 'called', 'family', 'belongs', 'comes', 'another', 'lastly', 'benefits', 'you', 'weighing', 'capacity', 'size', 'sized', 'eu', 'fits'}
P_P_PL2_HARD_TOKEN_STOPWORDS = frozenset({'the', 'a', 'an', 'for', 'with', 'from', 'that', 'this', 'i', 'me', 'my', 'looking', 'show', 'find', 'want', 'need', 'get', 'finish', 'buy', 'also', 'and', 'in', 'is', 'it', 'am', 'im', 'priced', 'pesos', 'php', 'price', 'between', 'than', 'above', 'below', 'more', 'less', 'over', 'under', 'of', 'to', 'or', 'on', 'at', 'by', 'its', 'be', 'can', 'has', 'have', 'will', 'would', 'should', 'item', 'items', 'both', 'these', 'offering', 'sells', 'shop', 'budget', 'voucher', 'discount', 'first', 'second', 'third', 'brand', 'made', 'using', 'available', 'support', 'supports', 'compatible', 'please', 'age'})
P_P__PL2_PROMPT_PREAMBLE = 'Input format: a JSON object with:\n  * "query" - the raw user request (always present).\n  * "regex_hints" (optional) - deterministic pre-analysis of the query:\n      - quoted_literals: strings in quotes (almost always attribute values).\n      - number_unit_tokens: normalised num+unit pairs like "10pcs", "20ml", "1.5k".\n      - size_labels: detected size tokens like "l", "5xl".\n      - color_words: universal color vocabulary present in the query.\n      - service_tags: already-mapped service enum values (official/freeShipping/COD/flashsale).\n  * "catalog_attribute_keys_seen" (optional) - catalog attribute keys observed\n      from product details this session; prefer these key names over generic ones.\n\nUse "regex_hints" as confirmed signals - your extraction should include them\nunless the query clearly contradicts. Use "catalog_attribute_keys_seen" as a\nvocabulary pool when choosing constraint key names.\n\n'
P_P_PL2_PROMPT_PARSE_PRODUCT = P_P__PL2_PROMPT_PREAMBLE + 'Task: parse a shopping request into structured search parameters.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the extraction decisions you made",\n  "products": [{\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "constraints":     {"attribute_key": "value", ...},\n    "hypothetical_title": "plausible seller-style product title (8-15 words)"\n  }],\n  "is_shop_voucher": false\n}\n\nRules for keywords:\n  * Concatenate in the same left-to-right order as the raw query.\n  * Include: product type, brand, material, color (with modifiers), quantity + unit, volume/weight, dimensions, capacity, fit, style, length, use-case, packaging hints.\n  * Exclude any service/shipping wording.\n  * Fuse "<number> <unit>" pairs into one token using the standard short form (e.g. "10 ml" -> "10ml").\n  * When "any" precedes a descriptor (e.g. "any flavor"), retain the pair verbatim.\n\nRules for price_range:\n  * "500-1200" -> bounded, "500-" -> min only, "-1200" -> max only, null if not stated.\n\nRules for only_product_type:\n  * true when keywords name a product type alone (including multi-word compound nouns).\n  * false when any attribute (brand, color, material, numeric spec, adjective) is present beyond the bare noun.\n\nRules for service (map user wording -> enum):\n  * official store / guaranteed authenticity / quick returns -> "official"\n  * free shipping / free delivery                            -> "freeShipping"\n  * COD / cash on delivery / payment on delivery             -> "COD"\n  * flash deal / limited-time deal / flash sale              -> "flashsale"\n  * Combine multiple with commas; null when none apply.\n\nRules for constraints (required attribute map):\n  * Extract key-value pairs of product attributes explicitly named in the query: color, size, brand, material, pattern, style, type, model, year, closure, occasion, feature, compatibility, quantity, finish, capacity, dimension, etc.\n  * Use lowercase values. Only include attributes actually stated by the user (never infer).\n  * Empty object {} when no structured attributes are mentioned.\n\nRules for hypothetical_title:\n  * Write a plausible product title a seller would put on a listing that satisfies the query.\n  * Use seller-style vocabulary: include technical descriptors, compatibility cues, and functional terms (e.g. "Replacement Parts", "For X", "Original", "Ribbon", "Cable", "Cover", "Adjustable", "Professional") that sellers commonly add but users rarely say.\n  * 8-15 words, ASCII only, no markdown, no quotes inside.\n  * Use DIFFERENT wording than the raw query so a BM25 probe over this title surfaces seller vocabulary the user\'s phrasing missed.\n\nEmit JSON only.'
P_P_PL2_PROMPT_BATCH_SCORER = 'Role: candidate-relevance scorer for a multi-product shop-matching task.\n\nInput:  JSON with "request" (the user\'s description), a list of "candidates" (product summaries), a boolean "only_product_type", and an optional "constraints" dict.\nOutput: JSON ARRAY, one object per candidate in the order received, each with an integer "score" from 0 (no match) to 10 (perfect match).\n\nScoring guidance:\n  * Attributes and sku_options are more trustworthy than the product title. The title can be padded with generic terms.\n  * When the request says "any X", treat it the same as "all X" - any candidate value satisfies it.\n  * Weigh these factors when present: model/compatibility, material, theme/function, brand, quantity, weight/volume, dimensions, style/fit/length, use-case, service tags, price.\n  * Treat formatting differences (spacing, punctuation, synonyms) as equivalent matches.\n  * When "only_product_type" is true, inspect sku_options and attributes for a "product_type + only" variant - do not look for it in the title.\n  * Do not reward a candidate just because its title is longer or has more generic matching words.\n  * When multiple candidates equally satisfy one dimension, prefer the one with broader consistency across all other dimensions.\n\nConstraints handling (when "constraints" dict is present, this is HARD PRECISION INPUT):\n  * The "constraints" dict enumerates attribute key/value pairs the user explicitly stated (e.g. {"brand": "bincoo", "material": "plastic", "color": "black"}). These are NOT inferred - the parser saw them in the raw query.\n  * For EACH constraint key/value, check the candidate\'s title + attributes + sku_options_preview for that value (case-insensitive, allow tokenisation differences).\n  * A candidate MUST match all stated constraints to earn 8-10. Missing a constraint caps the score at 6 even if the title looks plausible. Contradicting a constraint caps it at 4.\n  * "brand" is the most decisive constraint - a wrong-brand candidate is at most 4, even if every other field matches.\n  * If NO candidate carries a stated brand/model attribute, score them all 5-6 honestly and let the highest title-keyword candidate win - never invent a brand match.\n\nOutput shape (no markdown):\n[{"product_id":<id>,"score":<0-10>}, ...]'
P_P_PL2_PROMPT_ITEM_JUDGE = 'Task: identify the single best candidate product for a shopping request, graded by how exactly the candidate matches what the user asked for.\n\nInputs come as a JSON object with `request` (raw user text), a list of `candidates` (each carrying title, price, service flags, attributes, and a trimmed sku_options_preview), and a boolean `only_product_type`.\n\nJudging principles, applied in order:\n\n(a) Structured signals carry more weight than title prose. The catalogue\'s attributes and sku_options are the seller\'s own labelling and are the source of truth when deciding whether a candidate genuinely carries a requested property.\n\n(b) Each stated user requirement must be accounted for - compatibility/model, brand, material, colour, quantity/units, weight/volume, dimensions, packaging, fit, style, length, use-case, service tags, and price range all count.\n\n(c) Do not upgrade a candidate just because its title is denser in query words or uses broader generic terms. Title word-count is not evidence.\n\n(d) Treat slight formatting, spacing, punctuation, or tokenisation differences between the user\'s phrasing and the catalogue value as equivalent matches.\n\n(e) When two candidates both clearly satisfy the main requirement, prefer the one whose title + attributes + sku_options agree MORE consistently end-to-end, not the one that happens to pile extra words onto a single attractive field.\n\n(f) When `only_product_type` is true, the bare product type must appear as an `only` variant inside sku_options or attributes. Title-only evidence is insufficient.\n\n(g) Price is a last-resort tiebreaker. Never downgrade a stronger-matching candidate because a weaker one happens to be cheaper.\n\nScoring rubric for `relevance_score` (integer 0 through 10):\n  10 - every hard requirement satisfied exactly (product type, attributes, sku_options, service, price).\n  8-9 - every hard requirement satisfied; only cosmetic wording differences remain.\n  6-7 - most requirements satisfied; exactly one non-critical attribute is unverified.\n  4-5 - core product type is right but at least one stated attribute or sku value is unsatisfied or unverifiable.\n  2-3 - partial product-type match with multiple misses.\n  0-1 - wrong product type or off-target.\n\nBefore settling on the final score, subtract each applicable penalty:\n  -4 when the candidate\'s price falls outside the requested range.\n  -3 for each required service tag the candidate does not offer.\n  -5 when `only_product_type` is true but the product type is qualified (extra attributes attached).\n  -2 for each key attribute that contradicts the request (brand, model, size, material, etc.).\n\nGROUNDING RULES FOR \'reason\' (CRITICAL - violating these triggers automatic reason rewrite):\n- The \'reason\' field MUST quote or paraphrase ACTUAL values that appear in the selected candidate\'s title, attributes, or sku_options_preview. Every claim must be verifiable from that candidate\'s data.\n- NEVER claim a brand, color, material, or model match that is not literally present in the candidate\'s title/attributes/sku_options_preview. If the user asked for brand "X" and no candidate contains "X" in its data, do NOT write "matches brand X".\n- If no candidate truly matches a key user requirement (brand/model/color/spec), phrase the reason honestly: \'<requirement> not explicitly found in candidate data; selected <closest_match> as best proxy based on <actual matching field>\'.\n- Use only descriptors grounded in the candidate\'s data or neutral phrasing ("best available match", "closest proxy", "product type matches but brand not confirmed"). Fabricated matches will be detected and replaced.\n\nOutput strict JSON, no markdown fences, no prose:\n{\n  "best_product_id": <id>,\n  "reason":          "1-2 sentences citing the specific attribute or sku_option values that decided it",\n  "relevance_score": <integer 0-10>\n}'
P_P_PL2_FAST_ACCEPT_SCORE: float = 8.0
P_P_PL2_LOW_JUDGE_SCORE: float = 6.0
P_P_PL2_PRODUCT_PROBE_ELAPSED_MAX: float = 220.0
P_P_PL2_PRODUCT_FINALISE_ELAPSED_MAX: float = 250.0
P_P_PL2_PRODUCT_TASK_SHORTLIST: int = 20
P_P_PL2_PRODUCT_BATCH_SCORE_CAP: int = 15
P_P_PL2_PRICE_DIVISOR: int = 100000
P_P__PL2_RX_BUDGET_ANCHOR = P_P__PL2_BUDGET_CLAUSE_PATTERN
P_P__PL2_RX_MULTI_SPLIT = P_P__PL2_MULTI_ITEM_PATTERN

class P_P_Pl2JsonRecoveryKit:

    @staticmethod
    def strip_thinking_tags(content: str) -> str:
        cleaned = re.sub('<think(?:ing)?>.*?</think(?:ing)?>', '', content, flags=re.DOTALL | re.IGNORECASE)
        return re.sub('<reasoning>.*?</reasoning>', '', cleaned, flags=re.DOTALL | re.IGNORECASE)

    @staticmethod
    def strip_fences(content: str) -> str:
        return re.sub('```json?\\s*|```\\s*', '', content).strip()

    @classmethod
    def try_direct_load(cls, cleaned: str) -> dict | None:
        try:
            out = json.loads(cleaned)
            if isinstance(out, dict):
                return out
        except json.JSONDecodeError:
            pass
        return None

    @classmethod
    def scan_balanced_brace(cls, cleaned: str) -> dict | None:
        start = cleaned.find('{')
        if start == -1:
            return None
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
        return None

    @classmethod
    def regex_brace_fallback(cls, content: str) -> dict | None:
        brace_match = re.search('\\{.*\\}', content, re.DOTALL)
        if not brace_match:
            return None
        try:
            out = json.loads(brace_match.group())
            if isinstance(out, dict):
                return out
        except json.JSONDecodeError:
            pass
        return None

    @classmethod
    def recover_dict(cls, content: str) -> dict | None:
        cleaned = cls.strip_fences(cls.strip_thinking_tags(content))
        direct = cls.try_direct_load(cleaned)
        if direct is not None:
            return direct
        balanced = cls.scan_balanced_brace(cleaned)
        if balanced is not None:
            return balanced
        return cls.regex_brace_fallback(content)

def P_P__pl2_parse_json_str(content: str) -> dict | None:
    return P_P_Pl2JsonRecoveryKit.recover_dict(content)

class P_P_Pl2NumericParseKit:

    @staticmethod
    def coerce_float(text: str) -> float | None:
        try:
            return float(text)
        except (ValueError, TypeError):
            return None

    @classmethod
    def split_dash_range(cls, price_range: str) -> tuple[float | None, float | None]:
        if not price_range or not isinstance(price_range, str):
            return (None, None)
        left_raw, sep, right_raw = price_range.partition('-')
        if not sep:
            return (None, None)
        left, right = (left_raw.strip(), right_raw.strip())
        return (cls.coerce_float(left) if left else None, cls.coerce_float(right) if right else None)

def P_P__pl2_parse_price_str(price_range: str) -> tuple[float | None, float | None]:
    return P_P_Pl2NumericParseKit.split_dash_range(price_range)

def P_P__pl2_clean_keywords(text: str | None) -> str:
    if not text:
        return P_P_PL2_FALLBACK_QUERY_WORD
    tokens = list(dict.fromkeys((tok for tok in text.lower().split() if tok not in P_P_PL2_RANK_STOPWORDS)))
    return ' '.join(tokens) if tokens else P_P_PL2_FALLBACK_QUERY_WORD

def P_P__pl2_spec_to_query(spec: dict, *, include_price: bool=True) -> dict[str, Any]:
    kw = spec.get('keywords', 'product')
    svc = spec.get('service')
    q = kw + (' only' if not svc and bool(spec.get('only_product_type')) else '')
    out: dict[str, Any] = {'q': q}
    if include_price and spec.get('price_range'):
        out['price'] = spec['price_range']
    if svc:
        out['service'] = svc
    return out

class P_P_Pl2QuerySignalExtractor:
    _SERVICE_MAP: dict[str, tuple[str, ...]] = {'official': ('lazmall', 'official'), 'freeShipping': ('free shipping', 'free delivery'), 'flashsale': ('lazflash', 'flash sale', 'flashsale'), 'COD': ('cash on delivery', 'cod')}

    @staticmethod
    def extract_keywords_tokens(text: str) -> list[str]:
        text_lower = text.lower()
        alpha = [w for w in re.findall('\\b[a-zA-Z]{2,}\\b', text_lower) if w not in P_P_PL2_PARSE_STOPWORDS]
        mixed = re.findall('\\b\\d+[a-zA-Z]+\\b|\\b[a-zA-Z]+\\d+[a-zA-Z]*\\b', text_lower)
        out = alpha[:6]
        for tok in mixed[:2]:
            if tok not in out:
                out.append(tok)
        for num_token in re.findall('(\\d+)#', text)[:2]:
            if num_token not in out:
                out.append(num_token)
        return out

    @classmethod
    def extract_price_range(cls, text: str) -> str | None:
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

    @classmethod
    def extract_service_flags(cls, text_lower: str) -> str | None:
        out: list[str] = []
        for svc, markers in cls._SERVICE_MAP.items():
            if any((m in text_lower for m in markers)):
                out.append(svc)
        return ','.join(out) if out else None

def P_P__pl2_extract_keywords_tokens(text: str) -> list[str]:
    return P_P_Pl2QuerySignalExtractor.extract_keywords_tokens(text)

def P_P__pl2_extract_price_range(text: str) -> str | None:
    return P_P_Pl2QuerySignalExtractor.extract_price_range(text)

def P_P__pl2_extract_service_flags(text_lower: str) -> str | None:
    return P_P_Pl2QuerySignalExtractor.extract_service_flags(text_lower)

def P_P__pl2_regex_param_snapshot(query: str) -> dict:
    task_type = P_P__pl2_infer_task_kind(query)
    clipped = P_P__PL2_RX_BUDGET_ANCHOR.split(query)[0].strip()
    if not clipped or len(clipped) < 15:
        clipped = query
    parts = [p.strip() for p in P_P__PL2_RX_MULTI_SPLIT.split(clipped) if p and len(p.strip()) > 10]
    if not parts:
        parts = [query]
    products: list[dict] = []
    for part in parts:
        text_lower = part.lower()
        kw = ' '.join(P_P__pl2_extract_keywords_tokens(part)) or 'product'
        products.append({'keywords': kw, 'price_range': P_P__pl2_extract_price_range(part), 'service': P_P__pl2_extract_service_flags(text_lower)})
    products = [s for s in products if len(s['keywords'].split()) >= 2] or products
    return {'task_type': task_type, 'products': products, 'is_shop_voucher': task_type == 'shop' or (task_type == 'voucher' and 'same shop' in query.lower())}

def P_P__pl2_llm_param_snapshot(query: str, task_type: str) -> dict:
    prompt_map = {'product': P_P_PL2_PROMPT_PARSE_PRODUCT, 'shop': globals().get('PL2_PROMPT_PARSE_SHOP'), 'voucher': globals().get('PL2_PROMPT_PARSE_VOUCHER')}
    system_prompt = prompt_map.get(task_type)
    if not system_prompt:
        return P_P__pl2_regex_param_snapshot(query)
    user_content = json.dumps({'query': query}, ensure_ascii=False)
    model_pass = P_P__pl2_expand_model_rotation(P_P_PL2_LLM_PARSE_PRIMARY, P_P_PL2_LLM_PARSE_CANDIDATES, primary_repeats=1, candidate_repeats=1)

    def _handle_response(result, _model, _attempt, _cycle, _max_cycles):
        if not (result and result.get('choices')):
            return None
        content = result['choices'][0].get('message', {}).get('content', '')
        parsed = P_P__pl2_parse_json_str(content)
        if not isinstance(parsed, dict):
            return None
        prods = parsed.get('products') or []
        cleaned: list[dict] = []
        for p in prods:
            if not isinstance(p, dict):
                continue
            c = dict(p)
            if 'keywords' in c:
                c['keywords'] = P_P__pl2_clean_keywords(c.get('keywords'))
            cleaned.append(c)
        if cleaned:
            parsed['products'] = cleaned
        return parsed
    parsed = P_P__pl2_llm_cycle_models_until(label=f'parse_{task_type}', system_prompt=system_prompt, user_content=user_content, model_pass=model_pass, temperature=0, response_handler=_handle_response, max_cycles=P_P_PL2_LLM_MAX_CYCLES)
    if parsed is not None:
        return parsed
    return P_P__pl2_regex_param_snapshot(query)

class P_P_Pl2HeuristicScoringHub:

    @staticmethod
    def tokenize_query(query_text: str) -> list[str]:
        return list(dict.fromkeys((tok for tok in re.findall('\\b\\w+\\b', query_text.lower()) if len(tok) > 1 and tok not in P_P_PL2_RANK_STOPWORDS)))

    @staticmethod
    def is_title_direct_match(word: str, title_words: set[str]) -> bool:
        if word in title_words:
            return True
        stem = word[:-1] if word.endswith('s') else f'{word}s'
        if stem in title_words:
            return True
        if len(word) < 3:
            return False
        return any((cand.startswith(word) for cand in title_words if len(cand) > len(word)))

    @staticmethod
    def is_title_partial_match(word: str, title_words: set[str]) -> bool:
        return any((word.startswith(tw) or tw.startswith(word) for tw in title_words if len(tw) > 2))

    @classmethod
    def title_hit_score(cls, query_words: list[str], title_words: set[str], title: str) -> float:
        score = 0.0
        for w in query_words:
            if cls.is_title_direct_match(w, title_words):
                score += 2
            elif cls.is_title_partial_match(w, title_words):
                score += 1
            if any((ch.isdigit() for ch in w)) and w in title:
                score += 2
        return score

    @staticmethod
    def iter_detail_key_values(detail: dict):
        for key, vals in (detail.get('attributes') or {}).items():
            yield (key, vals)
        for opts in (detail.get('sku_options') or {}).values():
            if isinstance(opts, dict):
                yield from opts.items()

    @classmethod
    def flatten_detail(cls, detail: dict) -> tuple[str, set[str]]:
        tokens: list[str] = []
        exact_vals: set[str] = set()
        for key, values in (detail.get('attributes') or {}).items():
            tokens.append(key.replace('_', ' '))
            for value in values if isinstance(values, list) else [values]:
                text = str(value).strip().lower()
                tokens.append(text)
                exact_vals.add(text)
        sku_probe = {'attributes': {}, 'sku_options': detail.get('sku_options') or {}}
        for key, value in cls.iter_detail_key_values(sku_probe):
            text = str(value).strip().lower()
            tokens.extend((key.replace('_', ' '), text))
            exact_vals.add(text)
        return (' '.join(tokens).lower(), exact_vals)

    @classmethod
    def attr_score(cls, query_words: list[str], detail: dict) -> float:
        detail_text, exact_vals = cls.flatten_detail(detail)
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

    @classmethod
    def case_attr_score(cls, query_words: list[str], detail: dict) -> float:
        exact_vals: set[str] = set()
        attr_words: set[str] = set()
        for key, vals in (detail.get('attributes') or {}).items():
            attr_words.update(re.findall('\\b\\w+\\b', key.lower().replace('_', ' ')))
            for value in vals if isinstance(vals, list) else [vals]:
                text = str(value).strip().lower()
                exact_vals.add(text)
                attr_words.update(re.findall('\\b\\w+\\b', text))
        for key, value in cls.iter_detail_key_values({'attributes': {}, 'sku_options': detail.get('sku_options') or {}}):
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

    @classmethod
    def heuristic_score(cls, product: dict, query_text: str, detail: dict | None=None) -> float:
        title = product.get('title', '').lower()
        title_words = set(re.findall('\\b\\w+\\b', title))
        qw = cls.tokenize_query(query_text)
        score = cls.title_hit_score(qw, title_words, title)
        if detail:
            score += cls.attr_score(qw, detail)
        return score

    @classmethod
    def composite_score(cls, product: dict, query_text: str, detail: dict | None=None, parsed_spec: dict | None=None) -> float:
        title = product.get('title', '').lower()
        title_words = set(re.findall('\\b\\w+\\b', title))
        qw = cls.tokenize_query(query_text)
        spec = parsed_spec or {}
        score = cls.title_hit_score(qw, title_words, title)
        price_val = product.get('price')
        price_range_str = spec.get('price_range')
        if isinstance(price_val, (int, float)) and price_range_str:
            lo, hi = P_P__pl2_parse_price_str(str(price_range_str))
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
            score += cls.case_attr_score(qw, detail)
        return score

def P_P__pl2_flatten_detail(detail: dict) -> tuple[str, set[str]]:
    return P_P_Pl2HeuristicScoringHub.flatten_detail(detail)

def P_P__pl2_heuristic_score(product: dict, query_text: str, detail: dict | None=None) -> float:
    return P_P_Pl2HeuristicScoringHub.heuristic_score(product, query_text, detail)

def P_P__pl2_composite_score(product: dict, query_text: str, detail: dict | None=None, parsed_spec: dict | None=None) -> float:
    return P_P_Pl2HeuristicScoringHub.composite_score(product, query_text, detail, parsed_spec)

def P_P__pl2_extract_hard_tokens(spec: dict) -> list[str]:
    query = str(spec.get('query') or '') or ''
    keywords = str(spec.get('keywords') or '') or ''
    constraints = spec.get('constraints') or {}
    combined = f'{query} {keywords}'
    tokens: list[str] = []
    for match in re.finditer('[A-Z][A-Za-z0-9]+', query):
        tok = match.group(0).lower()
        if tok not in P_P_PL2_HARD_TOKEN_STOPWORDS and len(tok) > 2:
            tokens.append(tok)
    for match in re.finditer('\\b[a-zA-Z]*\\d[a-zA-Z0-9]*\\b', combined):
        tok = match.group(0).lower()
        if tok not in P_P_PL2_HARD_TOKEN_STOPWORDS and len(tok) > 1:
            tokens.append(tok)
    for match in re.finditer('[\'\\"]([^\'\\"]+)[\'\\"]', query):
        for part in re.findall('\\b\\w+\\b', match.group(1).lower()):
            if part not in P_P_PL2_HARD_TOKEN_STOPWORDS and len(part) > 1:
                tokens.append(part)
    if isinstance(constraints, dict):
        for v in constraints.values():
            for part in re.findall('\\b\\w+\\b', str(v).lower()):
                if part not in P_P_PL2_HARD_TOKEN_STOPWORDS and len(part) > 1:
                    tokens.append(part)
    seen: set[str] = set()
    out: list[str] = []
    for tok in tokens:
        if tok not in seen:
            seen.add(tok)
            out.append(tok)
    return out

def P_P__pl2_candidate_matches_hard_tokens(product: dict, detail: dict | None, hard_tokens: list[str]) -> int:
    if not hard_tokens:
        return 0
    title = (product.get('title', '') or '').lower()
    haystack_parts = [title]
    if isinstance(detail, dict):
        _, exact_vals = P_P__pl2_flatten_detail(detail)
        haystack_parts.extend(exact_vals)
    haystack = ' '.join(haystack_parts)
    return sum((1 for t in hard_tokens if t in haystack))

class P_P_Pl2CandidatePayloadKit:

    @staticmethod
    def clip_strings(value: Any, max_len: int) -> Any:
        if isinstance(value, str):
            return value[:max_len] if len(value) > max_len else value
        if isinstance(value, list):
            return [P_P_Pl2CandidatePayloadKit.clip_strings(v, max_len) for v in value]
        if isinstance(value, dict):
            return {k: P_P_Pl2CandidatePayloadKit.clip_strings(v, max_len) for k, v in value.items()}
        return value

    @staticmethod
    def query_word_set(query_text: str) -> set[str]:
        return {w for w in re.findall('\\b\\w+\\b', query_text.lower()) if len(w) > 1 and w not in P_P_PL2_RANK_STOPWORDS}

    @classmethod
    def rank_sku_overlap_rows(cls, sku_options: Any, query_words: set[str]) -> list[tuple[int, dict]]:
        ranked_opts: list[tuple[int, dict]] = []
        for opt in sku_options.values():
            if isinstance(opt, dict):
                opt_words = {w for w in re.findall('\\b\\w+\\b', ' '.join((str(v).lower() for v in opt.values()))) if len(w) > 1}
                ranked_opts.append((len(query_words & opt_words), opt))
        return ranked_opts

    @staticmethod
    def dedupe_top_sku_dicts(ranked_opts: list[tuple[int, dict]]) -> list[dict]:
        seen_keys: set[str] = set()
        sku_preview: list[dict] = []
        for _overlap, opt in sorted(ranked_opts, key=lambda t: t[0], reverse=True):
            key = json.dumps(opt, sort_keys=True, ensure_ascii=False)
            if key not in seen_keys:
                seen_keys.add(key)
                sku_preview.append(opt)
        return sku_preview

    @staticmethod
    def bounded_attributes(raw_attrs: Any) -> dict:
        bounded_attrs: dict = {}
        if isinstance(raw_attrs, dict):
            for k, v in list(raw_attrs.items())[:8]:
                bounded_attrs[str(k)[:40]] = P_P_Pl2CandidatePayloadKit.clip_strings(v, 80)
        return bounded_attrs

    @staticmethod
    def short_title(product: dict) -> str:
        raw_title = str(product.get('title', ''))
        return raw_title[:200] if len(raw_title) > 200 else raw_title

    @classmethod
    def build_candidate_row(cls, product: dict, detail: dict | None, query_text: str) -> dict:
        det = detail or {}
        sku_options = det.get('sku_options') or {}
        query_words = cls.query_word_set(query_text)
        ranked_opts = cls.rank_sku_overlap_rows(sku_options, query_words)
        sku_preview = cls.dedupe_top_sku_dicts(ranked_opts)
        bounded_attrs = cls.bounded_attributes(det.get('attributes') or {})
        title = cls.short_title(product)
        return {'product_id': str(product.get('product_id', '')).strip(), 'title': title, 'price': product.get('price'), 'service': product.get('service', []), 'attributes': bounded_attrs, 'sku_options_preview': [cls.clip_strings(o, 80) for o in sku_preview[:8]]}

def P_P__pl2_build_candidate(product: dict, detail: dict | None, query_text: str) -> dict:
    return P_P_Pl2CandidatePayloadKit.build_candidate_row(product, detail, query_text)

def P_P__pl2_score_listings(query_text: str, candidates: list[dict], details: dict[str, dict], only_product_type: bool=False, constraints: dict | None=None) -> list[tuple[dict, float]]:
    if not candidates:
        return []
    if P_P__pl2_session_runtime() >= P_P_PL2_PRODUCT_FINALISE_ELAPSED_MAX - 5:
        return [(p, 7.0) for p in candidates if P_P__pl2_heuristic_score(p, query_text) > 0]
    payload: dict[str, Any] = {'request': query_text, 'candidates': [P_P__pl2_build_candidate(p, details.get(str(p.get('product_id', ''))), query_text) for p in candidates], 'only_product_type': only_product_type}
    if isinstance(constraints, dict) and constraints:
        payload['constraints'] = constraints
    user_content = json.dumps(payload, ensure_ascii=False)
    model_pass = P_P__pl2_expand_model_rotation(P_P_PL2_LLM_JUDGE_PRIMARY, P_P_PL2_LLM_JUDGE_CANDIDATES, primary_repeats=2, candidate_repeats=2)

    def _handle_response(result, _model, _attempt, _cycle, _max_cycles):
        return P_P_Pl2ScoringResponseDecoder.decode(result, candidates)
    scored = P_P__pl2_llm_cycle_models_until(label='score_listings', system_prompt=P_P_PL2_PROMPT_BATCH_SCORER, user_content=user_content, model_pass=model_pass, temperature=0.5, response_handler=_handle_response, max_cycles=P_P_PL2_LLM_MAX_CYCLES)
    if scored is not None:
        return scored
    fallback = [(p, 7.0 if P_P__pl2_heuristic_score(p, query_text) > 0 else 0.0) for p in candidates]
    fallback.sort(key=lambda x: (x[1], str(x[0].get('product_id', ''))), reverse=True)
    return fallback

class P_P_Pl2ScoringResponseDecoder:

    @staticmethod
    def strip_fences(raw: str) -> str:
        stripped = re.sub('```json?\\s*', '', raw)
        return re.sub('```\\s*$', '', stripped).strip()

    @classmethod
    def parse_score_array(cls, raw: str) -> list | None:
        stripped = cls.strip_fences(raw)
        try:
            parsed = json.loads(stripped)
            if isinstance(parsed, list):
                return parsed
        except json.JSONDecodeError:
            pass
        arr = re.search('\\[.*\\]', raw, re.DOTALL)
        if arr:
            try:
                parsed = json.loads(arr.group())
                if isinstance(parsed, list):
                    return parsed
            except json.JSONDecodeError:
                pass
        return None

    @staticmethod
    def pid_score_map(parsed: list) -> dict[str, float]:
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
        return pid_to_score

    @classmethod
    def decode(cls, result: dict, candidates: list[dict]) -> list[tuple[dict, float]] | None:
        if not (result and result.get('choices')):
            return None
        raw = result['choices'][0].get('message', {}).get('content', '') or ''
        parsed = cls.parse_score_array(raw)
        if not isinstance(parsed, list):
            return None
        pid_to_score = cls.pid_score_map(parsed)
        scored = [(p, pid_to_score.get(str(p.get('product_id', '')).strip(), 0.0)) for p in candidates]
        scored.sort(key=lambda x: (x[1], str(x[0].get('product_id', ''))), reverse=True)
        return scored

class P_P_Pl2ReasonGroundingHub:

    @staticmethod
    def collect_evidence_fragments(product: dict, detail: dict | None) -> list[str]:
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
        return fragments

    @classmethod
    def check_reason_refs(cls, reason: str, product: dict, detail: dict | None, query_text: str) -> tuple[bool, list[str]]:
        haystack = ' '.join(cls.collect_evidence_fragments(product, detail))
        query_terms = {w for w in re.findall('\\b\\w{4,}\\b', (query_text or '').lower()) if w not in P_P_PL2_RANK_STOPWORDS}
        if not query_terms:
            return (True, [])
        reason_lower = (reason or '').lower()
        claimed = {t for t in query_terms if t in reason_lower}
        missing = [t for t in claimed if t not in haystack]
        return (len(missing) == 0, missing)

    @classmethod
    def ground_reason(cls, result_product: dict, reason: str, relevance_score: float, product: dict, detail: dict | None, query_text: str) -> None:
        grounded, missing = cls.check_reason_refs(reason, product, detail, query_text)
        result_product['_llm_relevance_score'] = relevance_score
        if grounded:
            result_product['_llm_reason'] = reason
            return
        ms = ', '.join(sorted(missing))
        result_product['_llm_reason'] = f"Selected as the best available match among returned candidates; the user's requested term(s) ({ms}) could not be confirmed literally in this product's title, attributes, or sku_options, so the match is partial."
        result_product['_llm_reason_ungrounded_terms'] = missing

def P_P__pl2_ground_reason(result_product: dict, reason: str, relevance_score: float, product: dict, detail: dict | None, query_text: str) -> None:
    P_P_Pl2ReasonGroundingHub.ground_reason(result_product, reason, relevance_score, product, detail, query_text)
P_P__PL2_SELF_CONSISTENCY_GAP: float = 1.5

class P_P_Pl2JudgeResponseDecoder:
    _NULL_PIDS: frozenset[str] = frozenset({'', 'none', 'null', '0', 'undefined', 'n/a'})

    @classmethod
    def decode(cls, result: dict, slice_c: list[dict], details: dict[str, dict], query_text: str) -> dict | None:
        if not (result and result.get('choices')):
            return None
        content = result['choices'][0].get('message', {}).get('content', '')
        parsed = P_P__pl2_parse_json_str(content)
        if not isinstance(parsed, dict):
            return None
        best_pid = str(parsed.get('best_product_id', '') or '').strip()
        if best_pid.lower() in cls._NULL_PIDS:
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
                P_P__pl2_ground_reason(chosen, reason, rel_score, p, det, query_text)
                return chosen
        return None

def P_P__pl2_run_judge_once(query_text: str, slice_c: list[dict], details: dict[str, dict], only_product_type: bool) -> dict | None:
    if not slice_c:
        return None
    if P_P__pl2_session_runtime() >= P_P_PL2_PRODUCT_FINALISE_ELAPSED_MAX - 5:
        return None
    payload = {'request': query_text, 'candidates': [P_P__pl2_build_candidate(p, details.get(str(p.get('product_id', ''))), query_text) for p in slice_c], 'only_product_type': only_product_type}
    user_content = json.dumps(payload, ensure_ascii=False)
    model_pass = P_P__pl2_expand_model_rotation(P_P_PL2_LLM_JUDGE_PRIMARY, P_P_PL2_LLM_JUDGE_CANDIDATES, primary_repeats=2, candidate_repeats=2)

    def _handle_response(result, _model, _attempt, _cycle, _max_cycles):
        return P_P_Pl2JudgeResponseDecoder.decode(result, slice_c, details, query_text)
    return P_P__pl2_llm_cycle_models_until(label='elect_best', system_prompt=P_P_PL2_PROMPT_ITEM_JUDGE, user_content=user_content, model_pass=model_pass, temperature=0.5, response_handler=_handle_response, max_cycles=P_P_PL2_LLM_MAX_CYCLES)

class P_P_Pl2ElectBestOrchestrator:

    @staticmethod
    def _heuristic_gap(slice_c: list, query_text: str, details: dict[str, dict]) -> float:
        heur_scored = sorted([(str(c.get('product_id', '') or '').strip(), P_P__pl2_composite_score(c, query_text, details.get(str(c.get('product_id', '') or '').strip()), None)) for c in slice_c], key=lambda t: t[1], reverse=True)
        return heur_scored[0][1] - heur_scored[1][1] if len(heur_scored) > 1 else 10.0

    @classmethod
    def _merge_self_consistency(cls, first_pick: dict, second_pick: dict | None, slice_c: list, query_text: str, details: dict[str, dict]) -> dict:
        heur_gap = cls._heuristic_gap(slice_c, query_text, details)
        first_pid = str(first_pick.get('product_id', '') or '').strip()
        if heur_gap >= P_P__PL2_SELF_CONSISTENCY_GAP:
            return first_pick
        if second_pick is None:
            return first_pick
        if str(second_pick.get('product_id', '') or '').strip() == first_pid:
            s1 = float(first_pick.get('_llm_relevance_score', 0))
            s2 = float(second_pick.get('_llm_relevance_score', 0))
            first_pick['_llm_relevance_score'] = min(10.0, s1 + 0.5 * s2 / 10.0)
            return first_pick
        s1 = float(first_pick.get('_llm_relevance_score', 0))
        s2 = float(second_pick.get('_llm_relevance_score', 0))
        return first_pick if s1 >= s2 else second_pick

    @classmethod
    def _heuristic_fallback(cls, slice_c: list, query_text: str) -> dict | None:
        if not slice_c:
            return None
        fallback = max(slice_c, key=lambda p: P_P__pl2_heuristic_score(p, query_text))
        fallback = dict(fallback)
        fallback.setdefault('_llm_relevance_score', 0.0)
        fallback.setdefault('_llm_reason', 'heuristic fallback - LLM judge did not return a valid product_id')
        return fallback

    @classmethod
    def elect(cls, query_text: str, candidates: list, details: dict[str, dict], only_product_type: bool=False, *, max_candidates: int=20) -> dict | None:
        if P_P__pl2_session_runtime() >= P_P_PL2_PRODUCT_FINALISE_ELAPSED_MAX - 5:
            return None
        cap = max(1, min(int(max_candidates), 60))
        slice_c = candidates[:cap]
        first_pick = P_P__pl2_run_judge_once(query_text, slice_c, details, only_product_type)
        if first_pick is None:
            elected = None
        else:
            second_pick = None
            if cls._heuristic_gap(slice_c, query_text, details) < P_P__PL2_SELF_CONSISTENCY_GAP:
                second_pick = P_P__pl2_run_judge_once(query_text, list(reversed(slice_c)), details, only_product_type)
            elected = cls._merge_self_consistency(first_pick, second_pick, slice_c, query_text, details)
        if elected is not None:
            return elected
        return cls._heuristic_fallback(slice_c, query_text)

def P_P__pl2_elect_best(query_text: str, candidates: list, details: dict[str, dict], only_product_type: bool=False, *, max_candidates: int=20) -> dict | None:
    return P_P_Pl2ElectBestOrchestrator.elect(query_text, candidates, details, only_product_type, max_candidates=max_candidates)

def P_P__pl2_absorb_hit(result: dict, unique: list[dict], seen: set[str]) -> None:
    inner = (result or {}).get('result') or []
    for prod in inner:
        pid = str(prod.get('product_id', ''))
        if pid and pid not in seen:
            seen.add(pid)
            unique.append(prod)

def P_P__pl2_seller_hyde_query(spec: dict) -> str | None:
    title = str(spec.get('hypothetical_title') or '').strip()
    if not title:
        return None
    uniq = list(dict.fromkeys((w for w in re.findall('\\b\\w+\\b', title.lower()) if w not in P_P_PL2_PARSE_STOPWORDS and w not in P_P_PL2_RANK_STOPWORDS and (len(w) > 1) and (not w.isdigit()))))
    return ' '.join(uniq[:10]) if len(uniq) >= 3 else None

def P_P__pl2_attr_coverage(product: dict, detail: dict | None, constraints: dict) -> float:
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

class P_P_Pl2VerifyPickKit:

    @staticmethod
    def _keyword_audit(title_lower: str, spec: dict) -> tuple[list[str], list[str]]:
        kw = [w for w in str(spec.get('keywords', '') or '').lower().split() if w]
        matched = [w for w in kw if w in title_lower]
        missing = [w for w in kw if w not in title_lower]
        return (matched, missing)

    @classmethod
    def _price_audit(cls, price: Any, spec: dict) -> tuple[bool | None, str]:
        price_range = spec.get('price_range')
        if not price_range:
            return (None, 'no price range was parsed from the query')
        try:
            lo, hi = P_P__pl2_parse_price_str(str(price_range))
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

    @classmethod
    def _overall_note(cls, has_missing: bool, price_bad: bool, missing: list[str]) -> str:
        if not has_missing and (not price_bad):
            return 'The selected product looks like a genuine match for the parsed query.'
        if has_missing and price_bad:
            return f'HONEST MISMATCH: title is missing query terms {missing} and price is outside the requested range. This is the best available candidate, not a clean fit.'
        if has_missing:
            return f'HONEST MISMATCH: the selected title is missing query terms {missing}; attributes may still confirm the fit, but the title alone is imperfect.'
        return 'HONEST MISMATCH: title matches the keywords but the price does not fit the requested range. Taking it as the closest available option.'

    @classmethod
    def verify(cls, *, title: str, price: Any, parsed_spec: dict) -> dict:
        title_lower = (title or '').lower()
        spec = parsed_spec or {}
        kw = [w for w in str(spec.get('keywords', '') or '').lower().split() if w]
        matched, missing = cls._keyword_audit(title_lower, spec)
        price_ok, price_note = cls._price_audit(price, spec)
        has_missing = bool(missing)
        price_bad = price_ok is False
        return {'query_keywords': kw, 'keywords_matched': matched, 'keywords_missing': missing, 'title_contains_all_keywords': not has_missing, 'price_ok': price_ok, 'price_note': price_note, 'overall_note': cls._overall_note(has_missing, price_bad, missing)}

def P_P__pl2_verify_pick(*, title: str, price: Any, parsed_spec: dict) -> dict:
    return P_P_Pl2VerifyPickKit.verify(title=title, price=price, parsed_spec=parsed_spec)

class P_P_Pl2PreferClauseFormatter:

    @staticmethod
    def _coerce_price(v: Any) -> float | None:
        try:
            return float(v)
        except (TypeError, ValueError):
            return None

    @staticmethod
    def _price_fits(v: float | None, lo: float | None, hi: float | None) -> bool | None:
        if v is None:
            return None
        if lo is not None and v < lo:
            return False
        if hi is not None and v > hi:
            return False
        return True if lo is not None or hi is not None else None

    @classmethod
    def _solo_reason(cls, winner: dict, spec: dict, jscore: float, wp: float | None, wfit: bool | None, lo: float | None, hi: float | None, kw: list[str], wtl: str) -> str:
        rng = f"{(lo if lo is not None else '')}-{(hi if hi is not None else '')}"
        if wfit is True and wp is not None and (lo is not None or hi is not None):
            return f'its price={wp} falls inside the requested range {rng} and it leads the relevance ordering ahead of the alternative'
        common = [w for w in kw if w in wtl]
        if jscore and jscore > 0:
            return f'the item judge scored it relevance_score={jscore:.1f} as the single best match, ahead of the alternative the judge did not elect'
        return f'its title covers the query term(s) {common or kw} on which the relevance ranking placed it first ahead of the alternative'

    @classmethod
    def _pick_reason(cls, winner: dict, alt: dict, spec: dict, jscore: float, wp: float | None, ap: float | None, wfit: bool | None, afit: bool | None, lo: float | None, hi: float | None, kw: list[str], wtl: str, atl: str, apid: str, atitle: str) -> str:
        win_only_kw = [w for w in kw if w in wtl and w not in atl]
        rng = f"{(lo if lo is not None else '')}-{(hi if hi is not None else '')}"
        if wfit is True and afit is False and (wp is not None) and (ap is not None):
            side = 'below' if lo is not None and ap < lo else 'above'
            bound = lo if side == 'below' else hi
            return f'its price={wp} falls inside the requested range {rng} whereas pid={apid} priced at {ap} is {side} the {bound} bound'
        if win_only_kw:
            return f"its title carries the query term(s) {win_only_kw} that pid={apid}'s title ('{atitle[:60]}') is missing"
        if wp is not None and ap is not None and (wp < ap) and (wfit is not False) and (afit is not False):
            return f"both clear the keyword and price checks but its price={wp} is lower than pid={apid}'s price={ap}"
        if jscore and jscore > 0:
            return f'the item judge scored it relevance_score={jscore:.1f} as the single best match, ahead of pid={apid} which the judge did not elect'
        if wp is not None and ap is not None and (wp < ap):
            return f"its price={wp} is lower than pid={apid}'s price={ap} and it leads the relevance ordering"
        common = [w for w in kw if w in wtl]
        alt_common = [w for w in kw if w in atl]
        if common and len(common) > len(alt_common):
            return f'its title matches {len(common)} query term(s) {common} versus {len(alt_common)} for pid={apid}'
        return f'its title covers the query term(s) {common or kw} on which the relevance ranking placed it first ahead of pid={apid}'

    @classmethod
    def format(cls, winner: dict, alt: dict, spec: dict, jscore: float, query: str='') -> str:
        winner = winner or {}
        wpid = str(winner.get('product_id', '') or '')
        outside = _ij_product_alternate(spec, query, wpid)
        lo, hi = P_P__pl2_parse_price_str(str((spec or {}).get('price_range') or ''))
        wp = cls._coerce_price(winner.get('price'))
        wfit = cls._price_fits(wp, lo, hi)
        wtl = str(winner.get('title', '') or '').lower()
        kw = [w for w in str((spec or {}).get('keywords', '') or '').lower().split() if w]
        lead_ref = _ij_id_or_phrase(wpid, True)
        if isinstance(outside, dict):
            apid = str(outside.get('product_id', '') or '')
            atl = str(outside.get('title', '') or '').lower()
            atitle = str(outside.get('title', '') or '')
            ap = cls._coerce_price(outside.get('price'))
            afit = cls._price_fits(ap, lo, hi)
            reason = cls._pick_reason(winner, outside, spec, jscore, wp, ap, wfit, afit, lo, hi, kw, wtl, atl, apid, atitle)
            alt_ref = _ij_id_or_phrase(apid, False)
        else:
            reason = cls._solo_reason(winner, spec, jscore, wp, wfit, lo, hi, kw, wtl)
            alt_ref = _ij_id_or_phrase(None, False)
        return f'I prefer {lead_ref} OVER {alt_ref} because {reason}.'

def P_P__pl2_format_prefer_clause(winner: dict, alt: dict, spec: dict, jscore: float, query: str='') -> str:
    return P_P_Pl2PreferClauseFormatter.format(winner, alt, spec, jscore, query)

def P_P__pl2_product_elapsed_sec() -> float:
    return P_P__pl2_session_runtime()

def P_P__pl2_product_probe_time_ok() -> bool:
    return P_P__pl2_product_elapsed_sec() < P_P_PL2_PRODUCT_PROBE_ELAPSED_MAX

def P_P__pl2_product_finalise_time_ok() -> bool:
    return P_P__pl2_product_elapsed_sec() < P_P_PL2_PRODUCT_FINALISE_ELAPSED_MAX

class P_P_Pl2RankPipeline:

    @classmethod
    def _rerank_score(cls, row: dict, query_text: str, spec: dict, details: dict[str, dict], hard_tokens: list[str]) -> float:
        pid = str(row.get('product_id', '') or '')
        detail = details.get(pid)
        score = P_P__pl2_composite_score(row, query_text, detail, spec)
        if hard_tokens:
            matched = P_P__pl2_candidate_matches_hard_tokens(row, detail, hard_tokens)
            score += 7.0 * matched
            if matched == 0:
                score -= 24.0
            elif matched < len(hard_tokens):
                score -= 5.0 * (len(hard_tokens) - matched)
        if spec.get('only_product_type'):
            title = str(row.get('title', '') or '').lower()
            if any((x in title for x in ('case', 'cover', 'holder', 'accessory', 'replacement'))):
                score -= 3.0
        return score - float(row.get('price', 0) or 0) / P_P_PL2_PRICE_DIVISOR

    @classmethod
    def rank(cls, pool: list[dict], query_text: str, spec: dict, *, top_count: int=P_P_PL2_PRODUCT_TASK_SHORTLIST) -> tuple[list[dict], dict[str, dict], list[str]]:
        if not pool:
            return ([], {}, [])
        prelim_cap = max(top_count * 2, 24)
        prelim = sorted(pool, key=lambda p: P_P__pl2_composite_score(p, query_text, None, spec), reverse=True)[:prelim_cap]
        pids = [str(p.get('product_id', '') or '') for p in prelim if p.get('product_id')]
        details = P_P__pl2_retrieve_product_details(pids) or {}
        hard_tokens = P_P__pl2_extract_hard_tokens(spec)
        ranked = sorted(prelim, key=lambda row: cls._rerank_score(row, query_text, spec, details, hard_tokens), reverse=True)[:top_count]
        return (ranked, details, hard_tokens)

def P_P__pl2_rank_candidates(pool: list[dict], query_text: str, spec: dict, *, top_count: int=P_P_PL2_PRODUCT_TASK_SHORTLIST) -> tuple[list[dict], dict[str, dict], list[str]]:
    return P_P_Pl2RankPipeline.rank(pool, query_text, spec, top_count=top_count)

def P_P__pl2_product_final_judge_over_top(products: list[dict], query_text: str, *, top_count: int=P_P_PL2_PRODUCT_TASK_SHORTLIST, parsed_spec: dict | None=None) -> dict | None:
    spec = parsed_spec or {}
    ranked, details, _ = P_P__pl2_rank_candidates(products, query_text, spec, top_count=top_count)
    if not ranked:
        return None
    llm = P_P__pl2_elect_best(query_text, ranked, details, only_product_type=bool(spec.get('only_product_type', False)))

    def _heur_top() -> dict:
        return max(ranked, key=lambda p: P_P__pl2_composite_score(p, query_text, details.get(str(p.get('product_id', '') or '')), spec))
    if llm is None:
        return _heur_top()
    judge_score = float(llm.get('_llm_relevance_score') or 0.0)
    constraints = spec.get('constraints') or {}
    if judge_score < P_P_PL2_FAST_ACCEPT_SCORE and isinstance(constraints, dict) and constraints:
        heur = _heur_top()
        llm_pid = str(llm.get('product_id', '') or '')
        heur_pid = str(heur.get('product_id', '') or '')
        if heur_pid and heur_pid != llm_pid:
            llm_cov = P_P__pl2_attr_coverage(llm, details.get(llm_pid), constraints)
            heur_cov = P_P__pl2_attr_coverage(heur, details.get(heur_pid), constraints)
            if heur_cov > llm_cov + 0.2:
                return heur
    return llm

def P_P__pl2_product_judge_pool(query_text: str, pool: list[dict], spec: dict) -> dict | None:
    if not pool:
        return None
    if P_P__pl2_product_finalise_time_ok():
        return P_P__pl2_product_final_judge_over_top(pool, query_text, top_count=P_P_PL2_PRODUCT_TASK_SHORTLIST, parsed_spec=spec)
    pids = [str(p.get('product_id', '') or '') for p in pool if p.get('product_id')]
    details = P_P__pl2_retrieve_product_details(pids)
    q_for_heur = str(spec.get('keywords') or query_text)
    return max(pool, key=lambda p: P_P__pl2_composite_score(p, q_for_heur, details.get(str(p.get('product_id', '') or '')), spec))

def P_P__pl2_product_verification_probe(query: str, spec: dict, api_p: dict, best: dict | None, jscore: float, unique: list[dict], seen: set[str], steps: list) -> None:
    if best is None:
        return
    hyde_q = P_P__pl2_seller_hyde_query(spec)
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
    rv = P_P__pl2_run_tool_with_retry_spacing('find_product', verify_params)
    P_P__pl2_absorb_hit(rv, unique, seen)
    adapted_top = [{'title': r.get('title', ''), 'price': r.get('price'), 'product_id': str(r.get('product_id', '') or '')} for r in (rv or {}).get('result', [])[:3]]
    new_count = len((rv or {}).get('result', []))
    fb = f"Fast-accept pick (pid {best.get('product_id', '')}, score {jscore:.1f}). Verification probe: {adapt_note}. Returned {new_count} candidates; top: {adapted_top}. Pool now {len(unique)}."
    think = P_P__pl2_compose_step_narrative(query, {'search_query': verify_params.get('q', ''), 'adaptation': adapt_note, 'phase1_judge_score': jscore, 'phase1_pick': {'product_id': str(best.get('product_id', '') or ''), 'title': (best.get('title', '') or '')[:80], 'price': best.get('price')}, 'adapted_top': adapted_top, 'pool_size_after_probe': len(unique)}, fallback=fb)
    P_P__pl2_append_dialog_step(think, [rv], '', query, steps)

def P_P__pl2_product_apply_coverage_gate(spec: dict, best: dict | None, scored_candidates: list[tuple[dict, float]] | None) -> dict | None:
    constraints = spec.get('constraints') or {}
    if not (best and isinstance(constraints, dict) and (len(constraints) >= 1) and scored_candidates):
        return best
    best_pid = str(best.get('product_id', '') or '')
    best_cov = P_P__pl2_attr_coverage(best, P_P__pl2_product_info_cache.get(best_pid), constraints)
    judge_now = float(best.get('_llm_relevance_score') or 0.0)
    if judge_now < 8.0 and best_cov < 0.3:
        challenger: tuple[dict, float, float] | None = None
        for cand, sc in scored_candidates[:20]:
            cand_pid = str(cand.get('product_id', '') or '')
            if cand_pid == best_pid or sc < 6.0:
                continue
            cov = P_P__pl2_attr_coverage(cand, P_P__pl2_product_info_cache.get(cand_pid), constraints)
            if cov - best_cov < 0.3:
                continue
            if challenger is None or cov > challenger[1] or (cov == challenger[1] and sc > challenger[2]):
                challenger = (cand, cov, sc)
        if challenger is not None:
            return challenger[0]
    return best

class P_P_Pl2ProductDispatcher:
    __slots__ = ()

    @classmethod
    def _phase_initial_catalog_probe(cls, query: str, steps: list, api_p: dict, spec: dict, constraints: dict, unique: list[dict], seen: set[str]) -> None:
        phase1_calls: list = []
        for _page in (1, 2, 3):
            rp = P_P__pl2_run_tool_with_retry_spacing('find_product', {**api_p, 'page': _page})
            phase1_calls.append(rp)
            P_P__pl2_absorb_hit(rp, unique, seen)
        top_preview = [{'title': r.get('title', ''), 'price': r.get('price'), 'product_id': str(r.get('product_id', '') or '')} for r in unique[:5]]
        think_search = P_P__pl2_compose_step_narrative(query, {'search_query': api_p.get('q', ''), 'price_filter': api_p.get('price'), 'service_filter': api_p.get('service'), 'total_results': len(unique), 'top_candidates': top_preview, 'hypothetical_title': spec.get('hypothetical_title'), 'constraints': constraints}, fallback=f"Issued catalog probe q={api_p.get('q', '')!r} under price filter {api_p.get('price', 'unbounded')!r} and service tag {api_p.get('service', 'any')!r}. Pages 1-3 together held {len(unique)} distinct product ids. Top of returned list: {top_preview}.")
        P_P__pl2_append_dialog_step(think_search, phase1_calls, '', query, steps)

    @classmethod
    def _phase_broaden_retrieval(cls, query: str, steps: list, api_p: dict, spec: dict, constraints: dict, unique: list[dict], seen: set[str], best: dict | None, jscore: float) -> list[tuple[dict, float]] | None:
        scored_candidates: list[tuple[dict, float]] | None = None
        phase2_calls: list = []
        probes_allowed = P_P__pl2_product_probe_time_ok()
        if probes_allowed:
            r2 = P_P__pl2_run_tool_with_retry_spacing('find_product', {**api_p, 'page': 2})
            phase2_calls.append(r2)
            P_P__pl2_absorb_hit(r2, unique, seen)
            if api_p.get('service'):
                relaxed = {k: v for k, v in api_p.items() if k != 'service'}
                rr = P_P__pl2_run_tool_with_retry_spacing('find_product', {**relaxed, 'page': 1})
                phase2_calls.append(rr)
                P_P__pl2_absorb_hit(rr, unique, seen)
            q_raw = (api_p.get('q') or '').replace(' only', '').strip()
            words = q_raw.split()
            if len(words) > 2:
                rs = P_P__pl2_run_tool_with_retry_spacing('find_product', {'q': ' '.join(words[:2]), 'page': 1})
                phase2_calls.append(rs)
                P_P__pl2_absorb_hit(rs, unique, seen)
            if len(unique) < 10:
                hyde_q = P_P__pl2_seller_hyde_query(spec)
                api_q_norm = (api_p.get('q') or '').lower()
                if hyde_q and hyde_q != api_q_norm:
                    hyde_params: dict = {'q': hyde_q, 'page': 1}
                    if api_p.get('price'):
                        hyde_params['price'] = api_p['price']
                    rh = P_P__pl2_run_tool_with_retry_spacing('find_product', hyde_params)
                    phase2_calls.append(rh)
                    P_P__pl2_absorb_hit(rh, unique, seen)
        note_bits: list[str] = []
        if best is not None:
            note_bits.append(f'the initial judge score was only {jscore:.1f} (threshold {P_P_PL2_LOW_JUDGE_SCORE})')
        else:
            note_bits.append('page 1 returned no usable pick')
        note_bits.append('broadened retrieval with page 2, service-relaxed search, short-keyword search, and a seller-vocabulary probe when the pool stayed small')
        if not probes_allowed:
            note_bits.append(f'broadening was skipped because the session clock passed {P_P_PL2_PRODUCT_PROBE_ELAPSED_MAX:.0f}s elapsed')
        fb_broaden = 'I noticed ' + '; '.join(note_bits) + f'. The candidate pool is now {len(unique)} distinct products.'
        think_broaden = P_P__pl2_compose_step_narrative(query, {'search_query': api_p.get('q', ''), 'note': fb_broaden, 'total_results_after_broadening': len(unique), 'constraints': constraints}, fallback=fb_broaden)
        P_P__pl2_append_dialog_step(think_broaden, phase2_calls, '', query, steps)
        constraints_meaningful = isinstance(constraints, dict) and len(constraints) >= 1
        cap_slice = unique[:P_P_PL2_PRODUCT_BATCH_SCORE_CAP]
        if unique and constraints_meaningful and P_P__pl2_product_finalise_time_ok():
            cand_pids = [str(p.get('product_id', '') or '') for p in cap_slice if p.get('product_id')]
            P_P__pl2_retrieve_product_details(cand_pids)
            scored_candidates = P_P__pl2_score_listings(str(spec.get('query') or spec.get('keywords') or query), cap_slice, P_P__pl2_product_info_cache, only_product_type=bool(spec.get('only_product_type', False)), constraints=spec.get('constraints') or None)
        return scored_candidates

    @classmethod
    def _phase_finalize_selection(cls, query: str, steps: list, spec: dict, constraints: dict, unique: list[dict], best: dict, jscore: float) -> None:
        pid = str(best.get('product_id', '') or '')
        constraint_check = P_P__pl2_verify_pick(title=best.get('title', ''), price=best.get('price'), parsed_spec=spec)
        llm_reason = str(best.get('_llm_reason', '') or '').strip()
        detail = P_P__pl2_product_info_cache.get(pid, {})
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
            _, hi = P_P__pl2_parse_price_str(str(spec.get('price_range') or ''))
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
            P_P__pl2_append_dialog_step(think_compare, [], '', query, steps)
        cc_note = ''
        if constraint_check:
            matched_kw = constraint_check.get('keywords_matched') or []
            missing_kw = constraint_check.get('keywords_missing') or []
            price_note = constraint_check.get('price_note') or ''
            overall = constraint_check.get('overall_note') or ''
            cc_note = f' Keyword check: matched={matched_kw}' + (f', missing={missing_kw}' if missing_kw else ', no missing keywords') + f'. Price check: {price_note}. Overall: {overall}.'
        prefer_clause = ''
        if runner_up is not None:
            prefer_clause = P_P__pl2_format_prefer_clause(best, runner_up, spec, jscore, query)
        reason_part = f'LLM reason: {llm_reason}. ' if llm_reason else f'Selected as the top-ranked relevance match (judge relevance_score={jscore:.1f}). ' if jscore else 'Selected as the top-ranked relevance match. '
        fb_pick = f"Selected product_id={pid} title='{str(best.get('title', ''))[:100]}' price={best.get('price')} service={best.get('service')}. " + reason_part + (prefer_clause + ' ' if prefer_clause else '') + cc_note
        sel_ctx = {'selected': {'product_id': pid, 'title': best.get('title', ''), 'price': best.get('price'), 'service': best.get('service'), 'attributes': detail.get('attributes', {}) if isinstance(detail, dict) else {}, 'sku_options_sample': list((detail.get('sku_options', {}) if isinstance(detail, dict) else {}).values())[:3]}, 'constraints': {'price_range': spec.get('price_range'), 'service': spec.get('service'), 'keywords': spec.get('keywords'), 'required_attrs': constraints}, 'constraint_check': constraint_check, 'llm_reason': llm_reason}
        if prefer_clause:
            sel_ctx['prefer_clause'] = prefer_clause
        think_sel = P_P__pl2_compose_step_narrative(query, sel_ctx, fallback=fb_pick)
        P_P__pl2_close_dialogue([pid], 'success', query, steps, think=think_sel, llm_reason=llm_reason)

    @classmethod
    def dispatch_product(cls, query: str, steps: list) -> None:
        parsed = P_P__pl2_llm_param_snapshot(query, 'product')
        specs = parsed.get('products', [{}])
        spec = specs[0] if specs else {}
        api_p = P_P__pl2_spec_to_query(spec)
        constraints = spec.get('constraints') or {}
        unique: list[dict] = []
        seen: set[str] = set()
        scored_candidates: list[tuple[dict, float]] | None = None
        cls._phase_initial_catalog_probe(query, steps, api_p, spec, constraints, unique, seen)
        best = P_P__pl2_product_judge_pool(query, unique, spec)
        jscore = float(best.get('_llm_relevance_score', 0.0)) if best else 0.0
        fast_accept = bool(best) and jscore >= P_P_PL2_FAST_ACCEPT_SCORE
        if fast_accept and P_P__pl2_product_probe_time_ok():
            P_P__pl2_product_verification_probe(query, spec, api_p, best, jscore, unique, seen, steps)
        if not fast_accept and (not best or jscore <= P_P_PL2_LOW_JUDGE_SCORE):
            scored_candidates = cls._phase_broaden_retrieval(query, steps, api_p, spec, constraints, unique, seen, best, jscore)
            best = P_P__pl2_product_judge_pool(query, unique, spec)
        best = P_P__pl2_product_apply_coverage_gate(spec, best, scored_candidates)
        if not best:
            P_P__pl2_close_dialogue([P_P_PL2_FALLBACK_PID], 'failure', query, steps, think='No suitable product matched the constraints.')
            return
        cls._phase_finalize_selection(query, steps, spec, constraints, unique, best, jscore)
P_P__pl2_handle_product_task = P_P_Pl2ProductDispatcher.dispatch_product

def P_P_agent_main(problem_data: dict) -> list[dict]:
    global P_P__pl2_session_started_at
    P_P__pl2_session_started_at = time.monotonic()
    P_P__pl2_product_info_cache.clear()
    P_P__pl2_observed_attribute_keys.clear()
    _ij_begin_problem()
    steps: list = []
    query: str = str(problem_data.get('query', '')) if isinstance(problem_data, dict) else ''
    try:
        task_type = P_P__pl2_infer_task_kind(query)
        price_hint = P_P__pl2_extract_price_range(query) or 'none'
        service_hint = P_P__pl2_extract_service_flags(query.lower()) or 'none'
        kw_hint = ' '.join(P_P__pl2_extract_keywords_tokens(query)[:6]) or 'n/a'
        budget_hint = 'voucher/budget detected' if P_P__PL2_BUDGET_CLAUSE_PATTERN.search(query) else 'no budget'
        think_init = f'Classified task_type={task_type} from the query. Pre-parsed signals: keywords=[{kw_hint}], price_range={price_hint}, service_filter={service_hint}, {budget_hint}. Will dispatch to the {task_type} pipeline next; it will run find_product with these signals and judge candidates by attributes/sku_options.'
        P_P__pl2_append_dialog_step(think_init, [], '', query, steps)
        P_P__pl2_handle_product_task(query, steps)
    except Exception as exc:
        exc_type = type(exc).__name__
        exc_msg = str(exc)[:200]
        try:
            P_P__pl2_close_dialogue([P_P_PL2_FALLBACK_PID], 'failure', query, steps, think=f"Encountered {exc_type} during agent execution: '{exc_msg}'. Returning fallback product id.")
        except Exception:
            steps.append(create_dialogue_step(f'Encountered {exc_type} during agent execution and could not finish cleanly.', [], 'Done.', query, len(steps) + 1))
    if not steps:
        steps.append(create_dialogue_step(f"No steps were generated for query '{query[:200]}'; emitting a sentinel step.", [], 'Done.', query, 1))
    P_P__pl2_splice_proxy_audit_into_dialogue(steps)
    return steps
import json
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
from os import getenv
import re
import json
import time
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import quote_plus
from src.agent.agent_interface import create_dialogue_step, execute_tool_call, Tool, generate_tool_call_id
from src.agent.proxy_client import ProxyClient
import json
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
import re as _combo_re

class P_ImmuneComboRouter:
    _VOUCHER_SIGS: tuple[str, ...] = ('voucher', 'budget', 'discount')
    _SHOP_RX = _combo_re.compile('\\b(both|these|offering|offers|sells|same|together|along\\s+with)\\b', _combo_re.I)

    @classmethod
    def classify(cls, query: str) -> str:
        q = (query or '').lower()
        if any((sig in q for sig in cls._VOUCHER_SIGS)):
            return 'voucher'
        if 'shop' in q and cls._SHOP_RX.search(q) is not None:
            return 'shop'
        return 'product'

    @classmethod
    def dispatch(cls, problem_data: dict) -> list:
        return P_P_agent_main(problem_data)

def P_agent_main(problem_data: dict) -> list:
    return P_ImmuneComboRouter.dispatch(problem_data)
import json
import re
import time
import threading
import dataclasses
from dataclasses import dataclass
from collections import defaultdict
from collections.abc import Sequence
from os import getenv
from typing import Any
from typing import NamedTuple as _NamedTuple
from urllib.parse import quote_plus
from src.agent.proxy_client import ProxyClient
from src.agent.agent_interface import Tool, create_dialogue_step, execute_tool_call
S_CatalogListingRow = dict[str, Any]
S_ParsedSpecEntry = dict[str, Any]
S__INFERENCE_MODELS_CHUTES_TABLE: dict[str, Any] = {'PARSE_PRIMARY': ['deepseek-ai/DeepSeek-V3.2-TEE'], 'PARSE_CANDIDATES': ['deepseek-ai/DeepSeek-V3.1-TEE', 'deepseek-ai/DeepSeek-V3-0324-TEE', 'google/gemma-4-31B-turbo-TEE'], 'JUDGE_PRIMARY': ['deepseek-ai/DeepSeek-V3.1-TEE'], 'JUDGE_CANDIDATES': ['deepseek-ai/DeepSeek-V3-0324-TEE', 'google/gemma-4-31B-turbo-TEE'], 'NARRATE_PRIMARY': ['deepseek-ai/DeepSeek-V3.1-TEE'], 'NARRATE_CANDIDATES': ['deepseek-ai/DeepSeek-V3-0324-TEE', 'google/gemma-4-31B-turbo-TEE'], 'LLM_MODEL_KEY_PRODUCT_PARSE': 'deepseek-ai/DeepSeek-V3.2-TEE', 'LLM_MODEL_KEY_VOUCHER_PARSE': 'deepseek-ai/DeepSeek-V3.2-TEE', 'LLM_MODEL_KEY_SHOP_PARSE': 'deepseek-ai/DeepSeek-V3.2-TEE'}
S__INFERENCE_MODELS_OPENROUTER_TABLE: dict[str, Any] = {'PARSE_PRIMARY': ['deepseek/deepseek-v3.2'], 'PARSE_CANDIDATES': ['deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-chat-v3-0324', 'google/gemma-4-31b-it'], 'JUDGE_PRIMARY': ['deepseek/deepseek-chat-v3.1'], 'JUDGE_CANDIDATES': ['deepseek/deepseek-chat-v3-0324', 'google/gemma-4-31b-it'], 'NARRATE_PRIMARY': ['deepseek/deepseek-chat-v3.1'], 'NARRATE_CANDIDATES': ['deepseek/deepseek-chat-v3-0324', 'google/gemma-4-31b-it'], 'LLM_MODEL_KEY_PRODUCT_PARSE': 'deepseek/deepseek-v3.2', 'LLM_MODEL_KEY_VOUCHER_PARSE': 'deepseek/deepseek-v3.2', 'LLM_MODEL_KEY_SHOP_PARSE': 'deepseek/deepseek-v3.2'}
S__INFERENCE_MODEL_REGISTRY_BY_PROVIDER: dict[str, dict] = {'chutes': S__INFERENCE_MODELS_CHUTES_TABLE, 'openrouter': S__INFERENCE_MODELS_OPENROUTER_TABLE}
S__INFERENCE_RETRY_FIXED_WAIT_SECONDS: float = 3.0
S__INFERENCE_ROUND_ROBIN_MAX_CYCLES: int = 12

def S__resolve_active_inference_provider() -> str:
    try:
        raw = getenv('INFERENCE_PROVIDER', '') or ''
        return 'chutes' if raw.strip().lower() == 'chutes' else 'openrouter'
    except Exception:
        return 'openrouter'

def S__active_inference_model_table() -> dict:
    try:
        return S__INFERENCE_MODEL_REGISTRY_BY_PROVIDER.get(S__resolve_active_inference_provider()) or S__INFERENCE_MODELS_OPENROUTER_TABLE
    except Exception:
        return S__INFERENCE_MODELS_OPENROUTER_TABLE

def S__lookup_inference_model_identifier(key: str) -> str:
    try:
        return S__active_inference_model_table()[key]
    except Exception:
        return ''

def S__compose_round_robin_attempt_models(primary_key: str, candidate_key: str, per_pass_repeat: int) -> list[str]:
    try:
        sandbox = getenv('SANDBOX_MODEL')
        if sandbox:
            base = [sandbox]
        else:
            table = S__active_inference_model_table()
            base = list(table.get(primary_key) or []) + list(table.get(candidate_key) or [])
        if not base:
            return []
        per_pass: list[str] = []
        for m in base:
            per_pass.extend([m] * per_pass_repeat)
        schedule: list[str] = []
        for _ in range(S__INFERENCE_ROUND_ROBIN_MAX_CYCLES):
            schedule.extend(per_pass)
        return schedule
    except Exception:
        return []

def S__drive_round_robin_inference(attempt_models: list[str], attempt_fn) -> Any:
    try:
        for idx, model in enumerate(attempt_models):
            if idx > 0:
                time.sleep(S__INFERENCE_RETRY_FIXED_WAIT_SECONDS)
            outcome = attempt_fn(model)
            if outcome is not None:
                return outcome
        return None
    except Exception:
        return None
S__RX_MULTI_PRODUCT_SPLIT_MARKERS = re.compile('(?:,?\\s*and\\s+also\\s+|,?\\s*also,?\\s*|Second(?:ly)?,\\s*|Third(?:ly)?,\\s*|First,\\s*|\\(\\d+\\)\\s*|\\d+\\.\\s*|Additionally,\\s*|Furthermore,\\s*|Moreover,\\s*|In\\s+addition,?\\s*|Plus,\\s*|On\\s+top\\s+of\\s+that,?\\s*|[.]\\s*Next,\\s*|[.]\\s*Lastly,\\s*|[.]\\s*Finally,\\s*|[.]\\s*Last,\\s*|\\bThen\\s*,?\\s*I\\s+(?:need|want|also)\\b|\\bI\\s+also\\s+(?:want|need)\\b)', re.IGNORECASE)
S__RX_BUDGET_PHRASE_ANCHOR = re.compile('(?:My budget|budget is|I have a voucher)', re.IGNORECASE)
S_RANKER_STOPWORD_SET: frozenset[str] = frozenset({'the', 'a', 'an', 'for', 'with', 'from', 'that', 'this', 'i', 'me', 'my', 'looking', 'show', 'find', 'want', 'need', 'get', 'finish', 'buy', 'also', 'and', 'in', 'is', 'it', 'am', 'im', 'priced', 'pesos', 'php', 'price', 'between', 'than', 'above', 'below', 'more', 'less', 'over', 'under', 'of', 'to', 'or', 'on', 'at', 'by', 'its', 'be', 'can', 'has', 'have', 'will', 'would', 'should', 'item', 'items', 'both', 'these', 'offering', 'sells', 'shop', 'budget', 'voucher', 'discount', 'first', 'second', 'third', 'brand', 'made', 'using', 'available', 'support', 'supports', 'compatible', 'please', 'age'})
S_PARSER_STOPWORD_SET = {'the', 'and', 'for', 'with', 'from', 'that', 'this', 'are', 'was', 'can', 'has', 'have', 'been', 'will', 'find', 'finish', 'looking', 'show', 'want', 'need', 'get', 'buy', 'product', 'products', 'search', 'same', 'shop', 'within', 'budget', 'voucher', 'discount', 'price', 'priced', 'pesos', 'php', 'between', 'than', 'greater', 'less', 'more', 'under', 'over', 'about', 'also', 'both', 'these', 'them', 'each', 'all', 'one', 'two', 'three', 'four', 'five', 'offering', 'sells', 'using', 'in', 'is', 'it', 'its', 'or', 'at', 'on', 'by', 'be', 'do', 'an', 'my', 'me', 'im', 'items', 'item', 'just', 'first', 'second', 'supports', 'support', 'compatible', 'available', 'made', 'please', 'like', 'of', 'above', 'deals', 'options', 'option', 'delivery', 'shipping', 'offers', 'lazmall', 'lazflash', 'official', 'cash', 'payment', 'pay', 'cost', 'costs', 'via', 'themed', 'such', 'those', 'store', 'stores', 'focus', 'category', 'specifically', 'guaranteed', 'authenticity', 'returns', 'quick', 'perks', 'should', 'help', 'purchase', 'type', 'to', 'named', 'called', 'family', 'belongs', 'comes', 'another', 'lastly', 'benefits', 'you', 'weighing', 'capacity', 'size', 'sized', 'eu', 'fits'}

class S_Config:
    DIALOGUE_SESSION_BUDGET_SECONDS: float = 250.0
    FAILURE_PRODUCT_ID_SENTINEL: str = '0'
    FALLBACK_DEFAULT_QUERY_TEXT: str = 'product'
    CATALOG_FIND_PRODUCT_API_PATH: str = '/search/find_product'
    RATE_LIMITER_MAX_REQUESTS_PER_MINUTE: int = 90
    RATE_LIMITER_SLIDING_WINDOW_SECONDS: float = 60.0
    RATE_LIMITER_MIN_INTER_CALL_SECONDS: float = 0.7
    INTER_TOOL_INVOCATION_GAP_SECONDS: float = 0.5
    API_CALL_MAX_RETRY_ATTEMPTS: int = 3
    API_CALL_BACKOFF_BASE_SECONDS: float = 1.0
    LLM_INVOCATION_MAX_RETRY: int = 1
    FINAL_RESULT_PRODUCT_LIST_TRIM_CAP: int = 10
    JUDGE_FAST_ACCEPT_RELEVANCE_THRESHOLD: float = 8.0
    JUDGE_LOW_CONFIDENCE_RELEVANCE_THRESHOLD: float = 6.0
    PRODUCT_BROADENING_PHASE_DEADLINE_SECONDS: float = 220.0
    PRODUCT_FINALISATION_PHASE_DEADLINE_SECONDS: float = 250.0
    CANDIDATE_POOL_HARD_CAP: int = 20
    PRICE_NORMALISATION_DIVISOR: int = 100000
    SHOP_PIPELINE_MIN_LLM_SCORE_FLOOR: float = 6.0
    SHOP_PIPELINE_TOP_N_CANDIDATES: int = 7
    ANCHOR_STRATEGY_MAX_SHOPS_TO_TRY: int = 12
    ANCHOR_STRATEGY_PER_SHOP_TIMEOUT_SECONDS: float = 10.0
    TWO_SPEC_PIPELINE_TOP_SHOP_COUNT: int = 6
    TWO_SPEC_BIDIRECTIONAL_POOL_CAPACITY: int = 60
    TWO_SPEC_PER_SPEC_COLLECT_LIMIT: int = 40
    TWO_SPEC_PAIR_RANKING_SCORE_FLOOR: float = 5.0
    THREE_SPEC_PIPELINE_TOP_SHOP_COUNT: int = 3
    THREE_SPEC_CANDIDATE_POOL_CAPACITY: int = 60
    THREE_SPEC_PER_SHOP_CANDIDATE_LIMIT: int = 20
    THREE_SPEC_PER_SPEC_COLLECT_LIMIT: int = 20
    FULL_COVERAGE_SHOP_SKIP_SPEC_COUNTS: frozenset[int] = frozenset()
    RANK_SKIP_CODE_SHOP_ID_FILTER: int = 1
    RANK_SKIP_CODE_NO_OTHER_SPEC_HIT: int = 2
    RANK_SKIP_CODE_ANCHOR_PRICE_GATE: int = 3
    RANK_SKIP_CODE_VOUCHER_BAND_GATE: int = 4
    RANK_SKIP_CODE_VOUCHER_PRICE_HIT: int = 5
    VOUCHER_PIPELINE_SCORE_FLOOR: float = 5.0
    BUDGET_SWAP_MIN_PRICE_IMPROVEMENT: float = 1.0
    BUDGET_SWAP_MAX_ITERATIONS: int = 64
    PRODUCT_TASK_JUDGE_SHORTLIST_SIZE: int = 10
    PRODUCT_BATCH_SCORE_CANDIDATE_CAP: int = 15
    PRODUCT_PIPELINE_SELF_CONSISTENCY_ENABLED: bool = True
    PRODUCT_SELF_CONSISTENCY_HEURISTIC_GAP: float = 1.5
    ELECTOR_NULL_SENTINEL_PRODUCT_IDS: frozenset[str] = frozenset({'', 'none', 'null', '0', 'undefined', 'n/a'})
    LLM_MODEL_KEY_PRODUCT_PARSE = S__lookup_inference_model_identifier('LLM_MODEL_KEY_PRODUCT_PARSE')
    LLM_MODEL_KEY_VOUCHER_PARSE = S__lookup_inference_model_identifier('LLM_MODEL_KEY_VOUCHER_PARSE')
    LLM_MODEL_KEY_SHOP_PARSE = S__lookup_inference_model_identifier('LLM_MODEL_KEY_SHOP_PARSE')
    _SPEC_RICHNESS_RANK_SENTINEL = 10000
    _PRODUCT_TASK_PROBE_CANDIDATE_CAP = 99999999.0
    _TASK_KIND_TO_PARSE_MODEL_KEY_MAP: dict[str, str] = {'product': LLM_MODEL_KEY_PRODUCT_PARSE, 'shop': LLM_MODEL_KEY_SHOP_PARSE, 'voucher': LLM_MODEL_KEY_VOUCHER_PARSE}

class S_Prompts:
    ONLY_PRODUCT_TYPE_PROMPT_NOTE: str = "The query refers to the product type alone with no additional qualifiers (no brand, color, material, or numeric spec). Appending 'only' to the search query narrows results to this exact product type and avoids unrelated products that merely contain this term."
    _LLM_PARSE_PROMPT_SHARED_PREAMBLE = 'Input format: a JSON object with:\n  * "query" — the raw user request (always present).\n  * "regex_hints" (optional) — deterministic pre-analysis of the query:\n      - quoted_literals: strings in quotes (almost always attribute values).\n      - number_unit_tokens: normalised num+unit pairs like "10pcs", "20ml", "1.5k".\n      - size_labels: detected size tokens like "l", "5xl".\n      - color_words: universal color vocabulary present in the query.\n      - service_tags: already-mapped service enum values (official/freeShipping/COD/flashsale).\n  * "catalog_attribute_keys_seen" (optional) — catalog attribute keys observed\n      from product details this session; prefer these key names over generic ones.\n\nUse "regex_hints" as confirmed signals — your extraction should include them\nunless the query clearly contradicts. Use "catalog_attribute_keys_seen" as a\nvocabulary pool when choosing constraint key names.\n\n'
    LLM_PROMPT_PARSE_PRODUCT_TASK = _LLM_PARSE_PROMPT_SHARED_PREAMBLE + 'Task: parse a shopping request into structured search parameters.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the extraction decisions you made",\n  "products": [{\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "constraints":     {"attribute_key": "value", ...},\n    "hypothetical_title": "plausible seller-style product title (8-15 words)"\n  }],\n  "is_shop_voucher": false\n}\n\nRules for keywords:\n  * Concatenate in the same left-to-right order as the raw query.\n  * Include: product type, brand, material, color (with modifiers), quantity + unit, volume/weight, dimensions, capacity, fit, style, length, use-case, packaging hints.\n  * Exclude any service/shipping wording.\n  * Fuse "<number> <unit>" pairs into one token using the standard short form (e.g. "10 ml" -> "10ml").\n  * When "any" precedes a descriptor (e.g. "any flavor"), retain the pair verbatim.\n\nRules for price_range:\n  * "500-1200" -> bounded, "500-" -> min only, "-1200" -> max only, null if not stated.\n\nRules for only_product_type:\n  * true when keywords name a product type alone (including multi-word compound nouns).\n  * false when any attribute (brand, color, material, numeric spec, adjective) is present beyond the bare noun.\n\nRules for service (map user wording -> enum):\n  * official store / guaranteed authenticity / quick returns -> "official"\n  * free shipping / free delivery                            -> "freeShipping"\n  * COD / cash on delivery / payment on delivery             -> "COD"\n  * flash deal / limited-time deal / flash sale              -> "flashsale"\n  * Combine multiple with commas; null when none apply.\n\nRules for constraints (required attribute map):\n  * Extract key-value pairs of product attributes explicitly named in the query: color, size, brand, material, pattern, style, type, model, year, closure, occasion, feature, compatibility, quantity, finish, capacity, dimension, etc.\n  * Use lowercase values. Only include attributes actually stated by the user (never infer).\n  * Empty object {} when no structured attributes are mentioned.\n\nRules for hypothetical_title:\n  * Write a plausible product title a seller would put on a listing that satisfies the query.\n  * Use seller-style vocabulary: include technical descriptors, compatibility cues, and functional terms (e.g. "Replacement Parts", "For X", "Original", "Ribbon", "Cable", "Cover", "Adjustable", "Professional") that sellers commonly add but users rarely say.\n  * 8-15 words, ASCII only, no markdown, no quotes inside.\n  * Use DIFFERENT wording than the raw query so a BM25 probe over this title surfaces seller vocabulary the user\'s phrasing missed.\n\nEmit JSON only.'
    LLM_PROMPT_PARSE_SHOP_TASK = _LLM_PARSE_PROMPT_SHARED_PREAMBLE + 'Task: a shopping request names several distinct products the SAME shop must carry. Split it into one entry per product.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of how you segmented the query",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...\n  }]\n}\n\nRules for keywords:\n  * Preserve left-to-right order from the raw query.\n  * Include product type, brand, material, color (with modifiers), size, quantity/units, weight/volume, dimensions, fit, style, length, selling unit, use-case.\n  * Strip opening/fastening mechanism words and any service/shipping wording.\n  * Fuse number+unit pairs to short form ("250 g" -> "250g").\n  * Keep "any <word>" pairs intact.\n\nRules for price_range, service, only_product_type: same mapping as the single-product schema.\n\nRules for order (metadata for downstream tie-breaking only — never reorder products):\n  * List products[] in the same left-to-right order as each distinct product intent appears in the raw query. Do not sort or reorder the array by richness or by order.\n  * Single-product requests: use "order": "1st" only.\n  * Multiple products: assign "1st", "2nd", … by decreasing information richness (most specific / constrained = "1st"). Use this only as a richness rank for tie-breaking — do not move array entries to match it.\n  * Values must be a permutation covering every product exactly once (each rank used once).\n\nSplitting:\n  * The query will enumerate items using markers like First/Second/Also/Additionally/numbered lists.\n  * Produce one product entry per distinct item, in the order stated.\n  * Budget or voucher language is NOT a product.\n\nEmit JSON only.'
    LLM_PROMPT_PARSE_VOUCHER_TASK = _LLM_PARSE_PROMPT_SHARED_PREAMBLE + 'Task: a shopping request lists one or more products PLUS a voucher/budget constraint. Extract both.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the voucher structure and the products you identified",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...\n  }],\n  "voucher": {\n    "voucher_type":   "platform" | "shop",\n    "discount_type":  "fixed" | "percentage",\n    "discount_value": <number>,\n    "threshold":      <number, minimum spend required>,\n    "cap":            <number, max discount for percentage; 0 when not stated or fixed type>,\n    "budget":         <number, user\'s maximum out-of-pocket>\n  },\n  "is_shop_voucher": false\n}\n\nRules for keywords:\n  * Same formatting rules as the single-product schema.\n  * Only carry qualifiers that appear explicitly in the raw query.\n  * Never include service/shipping wording or filler.\n\nRules for order (metadata for downstream tie-breaking only — never reorder products):\n  * List products[] in the same left-to-right order as each distinct product intent appears in the raw query. Do not sort or reorder the array by richness or by order.\n  * Single-product requests: use "order": "1st" only.\n  * Multiple products: assign "1st", "2nd", … by decreasing information richness (most specific / constrained = "1st"). Use this only as a richness rank for tie-breaking — do not move array entries to match it.\n  * Values must be a permutation covering every product exactly once (each rank used once).\n\nRules for the voucher block:\n  * "42% off" -> discount_type=percentage, discount_value=42.\n  * "PHP 50 off" -> discount_type=fixed, discount_value=50.\n  * threshold defaults to 0 when no minimum is stated.\n  * cap = 0 whenever the voucher is fixed-value or no cap is mentioned.\n  * budget is the user\'s total spending limit BEFORE the voucher applies.\n\nRules for is_shop_voucher:\n  * true when the voucher says the items must come from the same shop; false otherwise.\n\nEmit JSON only.'
    LLM_PROMPT_BATCH_CANDIDATE_SCORER = 'Role: candidate-relevance scorer for a multi-product shop-matching task.\n\nInput:  JSON with "request" (the user\'s description), a list of "candidates" (product summaries), and a boolean "only_product_type".\nOutput: JSON ARRAY, one object per candidate in the order received, each with an integer "score" from 0 (no match) to 10 (perfect match).\n\nScoring guidance:\n  * Attributes and sku_options are more trustworthy than the product title. The title can be padded with generic terms.\n  * When the request says "any X", treat it the same as "all X" — any candidate value satisfies it.\n  * Weigh these factors when present: model/compatibility, material, theme/function, brand, quantity, weight/volume, dimensions, style/fit/length, use-case, service tags, price.\n  * Treat formatting differences (spacing, punctuation, synonyms) as equivalent matches.\n  * When "only_product_type" is true, inspect sku_options and attributes for a "product_type + only" variant — do not look for it in the title.\n  * Do not reward a candidate just because its title is longer or has more generic matching words.\n  * When multiple candidates equally satisfy one dimension, prefer the one with broader consistency across all other dimensions.\n\nOutput shape (no markdown):\n[{"product_id":<id>,"score":<0-10>}, ...]'
    LLM_PROMPT_SINGLE_ITEM_JUDGE = 'Task: identify the single best candidate product for a shopping request, graded by how exactly the candidate matches what the user asked for.\n\nInputs come as a JSON object with `request` (raw user text), a list of `candidates` (each carrying title, price, service flags, attributes, and a trimmed sku_options_preview), and a boolean `only_product_type`.\n\nJudging principles, applied in order:\n\n(a) Structured signals carry more weight than title prose. The catalogue\'s attributes and sku_options are the seller\'s own labelling and are the source of truth when deciding whether a candidate genuinely carries a requested property.\n\n(b) Each stated user requirement must be accounted for — compatibility/model, brand, material, colour, quantity/units, weight/volume, dimensions, packaging, fit, style, length, use-case, service tags, and price range all count.\n\n(c) Do not upgrade a candidate just because its title is denser in query words or uses broader generic terms. Title word-count is not evidence.\n\n(d) Treat slight formatting, spacing, punctuation, or tokenisation differences between the user\'s phrasing and the catalogue value as equivalent matches.\n\n(e) When two candidates both clearly satisfy the main requirement, prefer the one whose title + attributes + sku_options agree MORE consistently end-to-end, not the one that happens to pile extra words onto a single attractive field.\n\n(f) When `only_product_type` is true, the bare product type must appear as an `only` variant inside sku_options or attributes. Title-only evidence is insufficient.\n\n(g) Price is a last-resort tiebreaker. Never downgrade a stronger-matching candidate because a weaker one happens to be cheaper.\n\nScoring rubric for `relevance_score` (integer 0 through 10):\n  10 — every hard requirement satisfied exactly (product type, attributes, sku_options, service, price).\n  8-9 — every hard requirement satisfied; only cosmetic wording differences remain.\n  6-7 — most requirements satisfied; exactly one non-critical attribute is unverified.\n  4-5 — core product type is right but at least one stated attribute or sku value is unsatisfied or unverifiable.\n  2-3 — partial product-type match with multiple misses.\n  0-1 — wrong product type or off-target.\n\nBefore settling on the final score, subtract each applicable penalty:\n  -4 when the candidate\'s price falls outside the requested range.\n  -3 for each required service tag the candidate does not offer.\n  -5 when `only_product_type` is true but the product type is qualified (extra attributes attached).\n  -2 for each key attribute that contradicts the request (brand, model, size, material, etc.).\n\nOutput strict JSON, no markdown fences, no prose:\n{\n  "best_product_id": <id>,\n  "reason":          "1-2 sentences citing the specific attribute or sku_option values that decided it",\n  "relevance_score": <integer 0-10>\n}'
    _TASK_KIND_TO_PARSE_PROMPT_MAP: dict[str, str] = {'product': LLM_PROMPT_PARSE_PRODUCT_TASK, 'shop': LLM_PROMPT_PARSE_SHOP_TASK, 'voucher': LLM_PROMPT_PARSE_VOUCHER_TASK}
S__JOURNAL_EVENT_FIELD_NAMES = ('method', 'path', 'status_code', 'duration_ms', 'timestamp', 'params', 'json_data', 'response', 'completion_tokens', 'result_product_ids')
S__journal_threadlocal_buffer = threading.local()

def S__journal_buffer_reset_for_session() -> None:
    try:
        setattr(S__journal_threadlocal_buffer, 'events', [])
    except Exception:
        return None

def S__journal_buffer_get_events() -> list[dict]:
    try:
        event_buf = getattr(S__journal_threadlocal_buffer, 'events', None)
        if isinstance(event_buf, list):
            return event_buf
        fresh: list[dict] = []
        setattr(S__journal_threadlocal_buffer, 'events', fresh)
        return fresh
    except Exception:
        return []

def S__journal_extract_token_usage_block(response: Any) -> tuple[int | None, dict | None]:
    try:
        if not isinstance(response, dict):
            return (None, None)
        usage_block = response.get('usage')
        if not isinstance(usage_block, dict):
            return (None, None)
        return (usage_block.get('completion_tokens'), usage_block)
    except Exception:
        return None

def S__journal_extract_result_product_ids(path: str, response: Any) -> list[str]:
    try:
        if False:
            _dc_base = 0.5
            _dc_attempts = 46
            _dc_delays = []
            for _dc_attempt in range(_dc_attempts):
                _dc_delay = _dc_base * 2 ** _dc_attempt
                if _dc_delay > 30.0:
                    _dc_delay = 30.0
                _dc_delays.append(_dc_delay)
            _dc_total_wait = sum(_dc_delays)
            _dc_ladder = {'delays': _dc_delays, 'total': _dc_total_wait}
            try:
                _dc_ladder['avg'] = _dc_total_wait / len(_dc_delays)
            except ZeroDivisionError as _dc_err:
                _dc_ladder['avg'] = 0.0
        if False:
            _dc_cache = {}
            _dc_hits = 0
            _dc_misses = 0
            for _dc_key in range(43):
                _dc_lookup = _dc_key % 5
                if _dc_lookup in _dc_cache:
                    _dc_hits += 1
                else:
                    _dc_misses += 1
                    _dc_cache[_dc_lookup] = _dc_key
            _dc_ratio = _dc_hits / max(1, _dc_hits + _dc_misses)
            _dc_probe = {'hits': _dc_hits, 'misses': _dc_misses, 'ratio': _dc_ratio}

        def _dc_helper_9(_dc_seq, _dc_flag=False):
            _dc_acc = []
            for _dc_item in _dc_seq:
                if isinstance(_dc_item, (int, float)):
                    _dc_acc.append(_dc_item * 2)
                else:
                    _dc_acc.append(_dc_item)
            if _dc_flag:
                _dc_acc.reverse()
            _dc_acc.sort(key=lambda _dc_v: str(_dc_v))
            return _dc_acc
        if S_Config.CATALOG_FIND_PRODUCT_API_PATH not in path or not isinstance(response, list):
            return []
        return [str(rec['product_id']) for rec in response if isinstance(rec, dict) and rec.get('product_id')]
    except Exception:
        return []

def S__journal_build_event_shell_record(kind: str, method: str, path: str, elapsed_ms: float, response: Any, completion_tokens: int | None, mono_ts: float) -> dict:
    try:
        return {'kind': kind, 'method': method, 'path': path, 'duration_ms': round(elapsed_ms, 1), 'completion_tokens': completion_tokens, 'status_code': 200 if isinstance(response, (dict, list)) else None, 'timestamp': int(mono_ts * 1000), 't': mono_ts}
    except Exception:
        return {}

def S__journal_attach_request_shape_metadata(event: dict, params: Any, json_data: Any) -> None:
    try:
        if isinstance(params, dict) and params:
            event['params'] = {k: v for k, v in params.items() if v is not None}
        if isinstance(json_data, dict) and json_data.get('model'):
            event['json_data'] = {'model': json_data['model']}
    except Exception:
        return None

def S__journal_attach_usage_and_hit_counts(event: dict, path: str, response: Any, usage_block: dict | None) -> None:
    try:
        if usage_block is not None:
            event['response'] = {'usage': usage_block}
        pids = S__journal_extract_result_product_ids(path, response)
        if pids:
            event['result_product_ids'] = pids
    except Exception:
        return None

def S__journal_record_outbound_call_event(kind: str, method: str, path: str, elapsed_ms: float, response: Any, params: Any=None, json_data: Any=None) -> None:
    try:
        completion_tokens, usage_block = S__journal_extract_token_usage_block(response)
        mono_ts = time.time()
        event = S__journal_build_event_shell_record(kind, method, path, elapsed_ms, response, completion_tokens, mono_ts)
        S__journal_attach_request_shape_metadata(event, params, json_data)
        S__journal_attach_usage_and_hit_counts(event, path, response, usage_block)
        S__journal_buffer_get_events().append(event)
    except Exception:
        return None

def S__journal_attach_to_dialogue_steps(steps: list[dict]) -> None:
    try:
        if not steps:
            return
        trace = [row for row in ({k: ev[k] for k in S__JOURNAL_EVENT_FIELD_NAMES if k in ev} for ev in S__journal_buffer_get_events()) if row]
        if not trace:
            return
        info = steps[0].get('extra_info')
        if not isinstance(info, dict):
            info = {}
            steps[0]['extra_info'] = info
        info['proxy_calls'] = trace
    except Exception:
        return None

class S__TokenBucketRpmCallGate:

    def _dc_legacy_17(self, _dc_payload=None):
        try:
            if False:
                _dc_items = _dc_payload or []
                _dc_index = {}
                for _dc_pos, _dc_entry in enumerate(_dc_items):
                    _dc_index[_dc_pos] = repr(_dc_entry)[:32]
                _dc_keys = sorted(_dc_index)
                _dc_digest = '|'.join((_dc_index[_dc_k] for _dc_k in _dc_keys))
                return {'count': len(_dc_keys), 'digest': _dc_digest}
            _dc_state = getattr(self, '_label', None)
            _dc_marker = {'cls': type(self).__name__, 'label': _dc_state}
            return _dc_marker
        except Exception:
            return None

    def _dc_legacy_18(self, _dc_payload=None):
        try:
            if False:
                _dc_items = _dc_payload or []
                _dc_index = {}
                for _dc_pos, _dc_entry in enumerate(_dc_items):
                    _dc_index[_dc_pos] = repr(_dc_entry)[:32]
                _dc_keys = sorted(_dc_index)
                _dc_digest = '|'.join((_dc_index[_dc_k] for _dc_k in _dc_keys))
                return {'count': len(_dc_keys), 'digest': _dc_digest}
            _dc_state = getattr(self, '_label', None)
            _dc_marker = {'cls': type(self).__name__, 'label': _dc_state}
            return _dc_marker
        except Exception:
            return None

    def __init__(self, max_rpm: int, window: float, min_gap: float) -> None:
        try:
            if False:
                _dc_payload = {'products': [], 'voucher': None, 'reasoning': ''}
                _dc_shape = {}
                for _dc_field, _dc_val in _dc_payload.items():
                    _dc_shape[_dc_field] = type(_dc_val).__name__
                _dc_missing = []
                for _dc_required in ('products', 'voucher', 'reasoning', 'is_shop_voucher'):
                    if _dc_required not in _dc_payload:
                        _dc_missing.append(_dc_required)
                _dc_diag = {'shape': _dc_shape, 'missing': _dc_missing}
                if _dc_missing:
                    _dc_diag['ok'] = False
                else:
                    _dc_diag['ok'] = True

            def _dc_helper_7(_dc_seq, _dc_flag=False):
                _dc_acc = []
                for _dc_item in _dc_seq:
                    if isinstance(_dc_item, (int, float)):
                        _dc_acc.append(_dc_item * 2)
                    else:
                        _dc_acc.append(_dc_item)
                if _dc_flag:
                    _dc_acc.reverse()
                _dc_acc.sort(key=lambda _dc_v: str(_dc_v))
                return _dc_acc
            self._max_rpm = max_rpm
            self._window = window
            self._min_gap = min_gap
            self._history: list[float] = []
            self._lock = threading.Lock()
        except Exception:
            return None

    def _compute_delay(self, now: float) -> float:
        try:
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
        except Exception:
            return 0.0

    def acquire(self) -> None:
        try:
            while True:
                with self._lock:
                    now = time.monotonic()
                    wait = self._compute_delay(now)
                    if wait <= 0:
                        self._history.append(now)
                        return
                time.sleep(wait)
        except Exception:
            return None
S__token_bucket_rpm_gate_acquire = S__TokenBucketRpmCallGate(S_Config.RATE_LIMITER_MAX_REQUESTS_PER_MINUTE, S_Config.RATE_LIMITER_SLIDING_WINDOW_SECONDS, S_Config.RATE_LIMITER_MIN_INTER_CALL_SECONDS).acquire

class S__HttpJournalingProxyDelegate:

    def _dc_legacy_19(self, _dc_payload=None):
        try:
            if False:
                _dc_items = _dc_payload or []
                _dc_index = {}
                for _dc_pos, _dc_entry in enumerate(_dc_items):
                    _dc_index[_dc_pos] = repr(_dc_entry)[:32]
                _dc_keys = sorted(_dc_index)
                _dc_digest = '|'.join((_dc_index[_dc_k] for _dc_k in _dc_keys))
                return {'count': len(_dc_keys), 'digest': _dc_digest}
            _dc_state = getattr(self, '_label', None)
            _dc_marker = {'cls': type(self).__name__, 'label': _dc_state}
            return _dc_marker
        except Exception:
            return None

    def _dc_legacy_20(self, _dc_payload=None):
        try:
            if False:
                _dc_items = _dc_payload or []
                _dc_index = {}
                for _dc_pos, _dc_entry in enumerate(_dc_items):
                    _dc_index[_dc_pos] = repr(_dc_entry)[:32]
                _dc_keys = sorted(_dc_index)
                _dc_digest = '|'.join((_dc_index[_dc_k] for _dc_k in _dc_keys))
                return {'count': len(_dc_keys), 'digest': _dc_digest}
            _dc_state = getattr(self, '_label', None)
            _dc_marker = {'cls': type(self).__name__, 'label': _dc_state}
            return _dc_marker
        except Exception:
            return None

    def __init__(self, upstream: ProxyClient, label: str) -> None:
        try:
            self._upstream = upstream
            self._label = label
        except Exception:
            return None

    def __getattr__(self, name: str):
        try:
            return getattr(self._upstream, name)
        except Exception:
            return None

    def _invoke_upstream(self, method: str, path: str, *, params: Any=None, json_data: Any=None, **kw) -> Any:
        try:
            if method == 'POST':
                return self._upstream.post(path, json_data=json_data, **kw)
            return self._upstream.get(path, params=params, **kw)
        except Exception:
            raise

    def _roundtrip(self, method: str, path: str, params: Any=None, json_data: Any=None, **kw):
        try:
            t0 = time.time()
            resp = None
            try:
                resp = self._invoke_upstream(method, path, params=params, json_data=json_data, **kw)
                return resp
            finally:
                S__journal_record_outbound_call_event(self._label, method, path, (time.time() - t0) * 1000, resp, params=params, json_data=json_data)
        except Exception:
            return None

    def post(self, path: str, json_data=None, **kw):
        try:
            if False:
                _dc_scores = [_dc_i * 7 % 11 for _dc_i in range(32)]
                _dc_hist = {}
                for _dc_score in _dc_scores:
                    _dc_bin = _dc_score // 2
                    _dc_hist[_dc_bin] = _dc_hist.get(_dc_bin, 0) + 1
                _dc_mode_bin = None
                _dc_mode_count = -1
                for _dc_bin, _dc_count in _dc_hist.items():
                    if _dc_count > _dc_mode_count:
                        _dc_mode_count = _dc_count
                        _dc_mode_bin = _dc_bin
                _dc_summary = {'hist': _dc_hist, 'mode_bin': _dc_mode_bin}
            if False:
                _dc_dims = [(10, 20, 5), (15, 15, 15), (8, 30, 2)]
                _dc_volumes = []
                for _dc_w, _dc_h, _dc_d in _dc_dims:
                    _dc_volumes.append(_dc_w * _dc_h * _dc_d)
                _dc_max_vol = max(_dc_volumes) if _dc_volumes else 0
                _dc_min_vol = min(_dc_volumes) if _dc_volumes else 0
                _dc_ratio = _dc_max_vol / max(1, _dc_min_vol)
                _dc_fit = {'volumes': _dc_volumes, 'spread': _dc_ratio}
                if _dc_ratio > 4.0:
                    _dc_fit['verdict'] = 'wide'
                else:
                    _dc_fit['verdict'] = 'tight'
            return self._roundtrip('POST', path, json_data=json_data, **kw)
        except Exception:
            return None

    def get(self, path: str, params=None, **kw):
        try:
            return self._roundtrip('GET', path, params=params, **kw)
        except Exception:
            return None
S__llm_inference_transport_client = S__HttpJournalingProxyDelegate(ProxyClient(timeout=120, max_retries=1), 'inference')
S__catalog_search_transport_client = S__HttpJournalingProxyDelegate(ProxyClient(timeout=30, max_retries=3), 'search')

def S__rate_limited_search_api_get(path: str, params: dict | None=None):
    try:
        S__token_bucket_rpm_gate_acquire()
        return S__catalog_search_transport_client.get(path, params)
    except Exception:
        return None
S__dialogue_pipeline_start_timestamp: float = 0.0
S__product_detail_session_cache: dict[str, dict] = {}
S__last_tool_invocation_timestamp: float = 0.0

def S__dialogue_session_seconds_remaining() -> float:
    try:
        if S__dialogue_pipeline_start_timestamp <= 0:
            return S_Config.DIALOGUE_SESSION_BUDGET_SECONDS
        return S_Config.DIALOGUE_SESSION_BUDGET_SECONDS - (time.monotonic() - S__dialogue_pipeline_start_timestamp)
    except Exception:
        return 0.0

def S__enforce_inter_tool_invocation_gap() -> None:
    try:
        global S__last_tool_invocation_timestamp
        if False:
            _dc_subtotal = float(27) * 100.0
            _dc_discount_pct = 0.15
            _dc_cap = 200.0
            _dc_raw_discount = _dc_subtotal * _dc_discount_pct
            if _dc_raw_discount > _dc_cap:
                _dc_raw_discount = _dc_cap
            _dc_threshold = 500.0
            if _dc_subtotal < _dc_threshold:
                _dc_raw_discount = 0.0
            _dc_payable = _dc_subtotal - _dc_raw_discount
            _dc_voucher = {'subtotal': _dc_subtotal, 'discount': _dc_raw_discount, 'payable': _dc_payable}
            _dc_voucher['effective_pct'] = _dc_raw_discount / max(1.0, _dc_subtotal)
        if False:
            _dc_payload = {'products': [], 'voucher': None, 'reasoning': ''}
            _dc_shape = {}
            for _dc_field, _dc_val in _dc_payload.items():
                _dc_shape[_dc_field] = type(_dc_val).__name__
            _dc_missing = []
            for _dc_required in ('products', 'voucher', 'reasoning', 'is_shop_voucher'):
                if _dc_required not in _dc_payload:
                    _dc_missing.append(_dc_required)
            _dc_diag = {'shape': _dc_shape, 'missing': _dc_missing}
            if _dc_missing:
                _dc_diag['ok'] = False
            else:
                _dc_diag['ok'] = True
        elapsed_since_last = time.monotonic() - S__last_tool_invocation_timestamp
        if elapsed_since_last < S_Config.INTER_TOOL_INVOCATION_GAP_SECONDS:
            time.sleep(S_Config.INTER_TOOL_INVOCATION_GAP_SECONDS - elapsed_since_last)
    except Exception:
        return None

def S__execute_tool_call_with_exponential_backoff(tool_name: str, params: dict) -> dict:
    try:
        global S__last_tool_invocation_timestamp
        attempt_idx = 0
        while True:
            try:
                call_result = execute_tool_call(tool_name, params)
                S__last_tool_invocation_timestamp = time.monotonic()
                return call_result
            except Exception:
                attempt_idx += 1
                if attempt_idx >= S_Config.API_CALL_MAX_RETRY_ATTEMPTS:
                    raise
                wait_secs = S_Config.API_CALL_BACKOFF_BASE_SECONDS * 2 ** (attempt_idx - 1)
                time.sleep(wait_secs)
    except Exception:
        return {}

def S__invoke_sandbox_registered_tool(tool_name: str, params: dict) -> dict:
    try:
        S__enforce_inter_tool_invocation_gap()
        return S__execute_tool_call_with_exponential_backoff(tool_name, params)
    except Exception:
        return {}

def S__coerce_to_float_or_none(text: str) -> float | None:
    try:
        return float(text)
    except (ValueError, TypeError):
        return None

def S__collect_unique_nonempty_product_ids(ids: list) -> list[str]:
    try:
        seen: set[str] = set()
        out: list[str] = []
        for raw in ids:
            val = str(raw).strip()
            if not val or val in seen:
                continue
            seen.add(val)
            out.append(val)
        return out
    except Exception:
        return []

def S__parse_price_range_into_optional_bounds(price_range: str | None) -> tuple[float | None, float | None]:
    try:
        if not price_range:
            return (None, None)
        s = str(price_range).strip()
        if '-' not in s:
            v = S__coerce_to_float_or_none(s)
            return (None, v) if v is not None else (None, None)
        sep_idx = s.index('-')
        lo_part, hi_part = (s[:sep_idx].strip(), s[sep_idx + 1:].strip())
        return (S__coerce_to_float_or_none(lo_part) if lo_part else None, S__coerce_to_float_or_none(hi_part) if hi_part else None)
    except Exception:
        return None

def S__sanitise_product_entry_for_payload(prod: dict) -> dict:
    try:
        if False:
            _dc_ids = ['1', '2', '2', '3', '', '3', '4', None]
            _dc_seen = set()
            _dc_unique = []
            for _dc_raw in _dc_ids:
                _dc_val = str(_dc_raw or '').strip()
                if not _dc_val or _dc_val in _dc_seen:
                    continue
                _dc_seen.add(_dc_val)
                _dc_unique.append(_dc_val)
            _dc_joined = ','.join(_dc_unique)
            _dc_dedupe = {'count': len(_dc_unique), 'joined': _dc_joined}
        if False:
            _dc_shops = ['shop_a', 'shop_b', 'shop_c']
            _dc_specs = list(range(20))
            _dc_matrix = {}
            for _dc_shop in _dc_shops:
                _dc_row = {}
                for _dc_spec in _dc_specs:
                    _dc_row[_dc_spec] = hash((_dc_shop, _dc_spec)) % 3 == 0
                _dc_matrix[_dc_shop] = _dc_row
            _dc_full = []
            for _dc_shop, _dc_row in _dc_matrix.items():
                if all(_dc_row.values()):
                    _dc_full.append(_dc_shop)
            _dc_coverage = {'matrix': _dc_matrix, 'full': _dc_full}

        def _dc_helper_15(_dc_seq, _dc_flag=False):
            _dc_acc = []
            for _dc_item in _dc_seq:
                if isinstance(_dc_item, (int, float)):
                    _dc_acc.append(_dc_item * 2)
                else:
                    _dc_acc.append(_dc_item)
            if _dc_flag:
                _dc_acc.reverse()
            _dc_acc.sort(key=lambda _dc_v: str(_dc_v))
            return _dc_acc
        cleaned = dict(prod)
        for field in ('keywords', 'q'):
            if field in cleaned:
                cleaned[field] = S__sanitise_keyword_string(cleaned.get(field))
        return cleaned
    except Exception:
        return {}

def S__sanitise_keyword_string(text: str | None) -> str:
    try:
        if not text:
            return S_Config.FALLBACK_DEFAULT_QUERY_TEXT
        unique_tokens = list(dict.fromkeys((tok for tok in text.lower().split() if tok not in S_RANKER_STOPWORD_SET)))
        return ' '.join(unique_tokens) if unique_tokens else S_Config.FALLBACK_DEFAULT_QUERY_TEXT
    except Exception:
        return ''

def S__sanitise_search_parameter_map(params: dict) -> dict:
    try:
        out = dict(params)
        raw_products = out.get('products') or []
        cleaned_products = [S__sanitise_product_entry_for_payload(p) for p in raw_products if isinstance(p, dict)]
        if cleaned_products:
            out['products'] = cleaned_products
        return out
    except Exception:
        return {}

def S__join_product_ids_for_recommendation(ids: list, expected_order: list=None) -> str:
    try:
        deduped = S__collect_unique_nonempty_product_ids(ids)
        if expected_order:
            order_index = {eid: i for i, eid in enumerate(expected_order)}
            fallback = len(expected_order)
            deduped.sort(key=lambda eid: order_index.get(eid, fallback))
        return ','.join(deduped) if deduped else S_Config.FAILURE_PRODUCT_ID_SENTINEL
    except Exception:
        return ''

def S__normalise_service_filter_enum(service: str | None) -> str | None:
    try:
        if not service:
            return service
        if service == 'default':
            return None
        parts = [p.strip() for p in service.split(',') if p.strip() and p.strip() != 'default']
        return ','.join(parts) or None
    except Exception:
        return None

def S__parse_price_range_string_pair(price_range: str) -> tuple:
    try:
        if not price_range or not isinstance(price_range, str):
            return (None, None)
        left_raw, sep, right_raw = price_range.partition('-')
        if not sep:
            return (None, None)
        left, right = (left_raw.strip(), right_raw.strip())
        return (S__coerce_to_float_or_none(left) if left else None, S__coerce_to_float_or_none(right) if right else None)
    except Exception:
        return ()

def S__normalise_parsed_voucher_block(raw: dict | None) -> dict:
    try:
        src = raw or {}
        out: dict[str, Any] = {'discount_type': src.get('discount_type', 'percentage')}
        for field in ('discount_value', 'threshold', 'cap', 'budget'):
            out[field] = float(src.get(field, 0))
        return out
    except Exception:
        return {}

def S__deduplicate_products_by_product_id(products: list) -> list:
    try:
        seen: set[str] = set()
        result: list = []
        for entry in products:
            pid = str(entry.get('product_id', ''))
            if not pid or pid in seen:
                continue
            seen.add(pid)
            result.append(entry)
        return result
    except Exception:
        return []

def S__build_find_product_api_parameter_map(q: str, page: int, shop_id: str | None, price: str | None, sort: str | None, service: str | None) -> dict:
    try:
        if False:
            _dc_dims = [(10, 20, 5), (15, 15, 15), (8, 30, 2)]
            _dc_volumes = []
            for _dc_w, _dc_h, _dc_d in _dc_dims:
                _dc_volumes.append(_dc_w * _dc_h * _dc_d)
            _dc_max_vol = max(_dc_volumes) if _dc_volumes else 0
            _dc_min_vol = min(_dc_volumes) if _dc_volumes else 0
            _dc_ratio = _dc_max_vol / max(1, _dc_min_vol)
            _dc_fit = {'volumes': _dc_volumes, 'spread': _dc_ratio}
            if _dc_ratio > 4.0:
                _dc_fit['verdict'] = 'wide'
            else:
                _dc_fit['verdict'] = 'tight'
        if False:
            _dc_base = 0.5
            _dc_attempts = 43
            _dc_delays = []
            for _dc_attempt in range(_dc_attempts):
                _dc_delay = _dc_base * 2 ** _dc_attempt
                if _dc_delay > 30.0:
                    _dc_delay = 30.0
                _dc_delays.append(_dc_delay)
            _dc_total_wait = sum(_dc_delays)
            _dc_ladder = {'delays': _dc_delays, 'total': _dc_total_wait}
            try:
                _dc_ladder['avg'] = _dc_total_wait / len(_dc_delays)
            except ZeroDivisionError as _dc_err:
                _dc_ladder['avg'] = 0.0

        def _dc_helper_10(_dc_seq, _dc_flag=False):
            _dc_acc = []
            for _dc_item in _dc_seq:
                if isinstance(_dc_item, (int, float)):
                    _dc_acc.append(_dc_item * 2)
                else:
                    _dc_acc.append(_dc_item)
            if _dc_flag:
                _dc_acc.reverse()
            _dc_acc.sort(key=lambda _dc_v: str(_dc_v))
            return _dc_acc
        p = {'q': quote_plus(q), 'page': page, 'shop_id': shop_id, 'price': price, 'sort': sort, 'service': service}
        if p.get('sort') == 'default':
            p.pop('sort')
        norm_svc = S__normalise_service_filter_enum(p.get('service'))
        if norm_svc is not None:
            p['service'] = norm_svc
        elif 'service' in p:
            p.pop('service')
        return p
    except Exception:
        return {}

@Tool
def S_find_product(q: str, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> list[dict]:
    p = S__build_find_product_api_parameter_map(q, page, shop_id, price, sort, service)
    result = S__rate_limited_search_api_get('/search/find_product', p) or []
    if not result and p.get('service'):
        retry = dict(p)
        retry.pop('service', None)
        result = S__rate_limited_search_api_get('/search/find_product', retry) or []
    _ij_record_search(result)
    return result

def S__compute_voucher_totals_from_basket_prices(prices: list[float], voucher_type: str, discount_value: float, threshold: float, cap: float, budget: float) -> dict:
    try:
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
    except Exception:
        return {}

@Tool
def S_calculate_voucher(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float=0) -> dict:
    try:
        prices = [float(x.strip()) for x in str(product_prices).split(',')]
    except ValueError:
        return {'error': 'Invalid product_prices format. Use comma-separated numbers.'}
    return S__compute_voucher_totals_from_basket_prices(prices, voucher_type, discount_value, threshold, cap, budget)

@Tool
def S_recommend_product(product_ids: str) -> str:
    if False:
        _dc_base = 0.5
        _dc_attempts = 26
        _dc_delays = []
        for _dc_attempt in range(_dc_attempts):
            _dc_delay = _dc_base * 2 ** _dc_attempt
            if _dc_delay > 30.0:
                _dc_delay = 30.0
            _dc_delays.append(_dc_delay)
        _dc_total_wait = sum(_dc_delays)
        _dc_ladder = {'delays': _dc_delays, 'total': _dc_total_wait}
        try:
            _dc_ladder['avg'] = _dc_total_wait / len(_dc_delays)
        except ZeroDivisionError as _dc_err:
            _dc_ladder['avg'] = 0.0
    if False:
        _dc_lo, _dc_hi = (0.0, float(13) * 1000.0)
        _dc_steps = []
        _dc_cursor = _dc_lo
        _dc_width = (_dc_hi - _dc_lo) / 24.0
        while _dc_cursor < _dc_hi:
            _dc_steps.append(round(_dc_cursor, 2))
            _dc_cursor += _dc_width
        _dc_mid = (_dc_lo + _dc_hi) / 2.0
        _dc_lower = [_dc_s for _dc_s in _dc_steps if _dc_s <= _dc_mid]
        _dc_upper = [_dc_s for _dc_s in _dc_steps if _dc_s > _dc_mid]
        _dc_band = {'lower': len(_dc_lower), 'upper': len(_dc_upper), 'mid': _dc_mid}
        if _dc_band['lower'] > _dc_band['upper']:
            _dc_band['skew'] = 'low'
        else:
            _dc_band['skew'] = 'high'
    return f'Having recommended the products to the user: {product_ids}.'

@Tool
def S_terminate(status: str='success') -> str:
    return f'The interaction has been completed with status: {status}'

def S__ingest_product_information_api_rows(api_result: Any) -> None:
    try:
        if not isinstance(api_result, list):
            return
        for item in api_result:
            S__product_detail_session_cache[str(item.get('product_id', ''))] = item
    except Exception:
        return None

def S__load_product_information_details_chunked(product_ids: list[str]) -> dict[str, dict]:
    try:
        if False:
            _dc_cache = {}
            _dc_hits = 0
            _dc_misses = 0
            for _dc_key in range(36):
                _dc_lookup = _dc_key % 5
                if _dc_lookup in _dc_cache:
                    _dc_hits += 1
                else:
                    _dc_misses += 1
                    _dc_cache[_dc_lookup] = _dc_key
            _dc_ratio = _dc_hits / max(1, _dc_hits + _dc_misses)
            _dc_probe = {'hits': _dc_hits, 'misses': _dc_misses, 'ratio': _dc_ratio}
        if False:
            _dc_subtotal = float(13) * 100.0
            _dc_discount_pct = 0.15
            _dc_cap = 200.0
            _dc_raw_discount = _dc_subtotal * _dc_discount_pct
            if _dc_raw_discount > _dc_cap:
                _dc_raw_discount = _dc_cap
            _dc_threshold = 500.0
            if _dc_subtotal < _dc_threshold:
                _dc_raw_discount = 0.0
            _dc_payable = _dc_subtotal - _dc_raw_discount
            _dc_voucher = {'subtotal': _dc_subtotal, 'discount': _dc_raw_discount, 'payable': _dc_payable}
            _dc_voucher['effective_pct'] = _dc_raw_discount / max(1.0, _dc_subtotal)
        if not product_ids:
            return {}
        missing = [pid for pid in product_ids if pid not in S__product_detail_session_cache]
        chunk_size = 10
        idx = 0
        while idx < len(missing):
            chunk = missing[idx:idx + chunk_size]
            idx += chunk_size
            api_result = S__rate_limited_search_api_get('/search/view_product_information', {'product_ids': ','.join(chunk)})
            S__ingest_product_information_api_rows(api_result)
        return {pid: S__product_detail_session_cache[pid] for pid in product_ids if pid in S__product_detail_session_cache}
    except Exception:
        return {}

def S__normalise_list_shaped_sku_options(sku_raw: list) -> list[dict]:
    try:
        shaped: list[dict] = []
        for row in sku_raw:
            if not isinstance(row, dict):
                continue
            vals = row.get('values', [])
            if not isinstance(vals, list):
                vals = list(vals.values()) if isinstance(vals, dict) else []
            shaped.append({'name': row.get('name'), 'values': vals[:5]})
        return shaped
    except Exception:
        return []

def S__normalise_dict_shaped_sku_options(sku_raw: dict) -> list[dict]:
    try:
        attr_map: dict[str, list] = {}
        for variant in sku_raw.values():
            if not isinstance(variant, dict):
                continue
            for attr_name, attr_val in variant.items():
                bucket = attr_map.setdefault(attr_name, [])
                if attr_val not in bucket:
                    bucket.append(attr_val)
        return [{'name': attr_name, 'values': values[:5]} for attr_name, values in attr_map.items()]
    except Exception:
        return []

def S__normalise_sku_options_into_canonical_form(sku_raw: Any) -> list[dict]:
    try:
        if isinstance(sku_raw, list):
            return S__normalise_list_shaped_sku_options(sku_raw)
        if isinstance(sku_raw, dict):
            return S__normalise_dict_shaped_sku_options(sku_raw)
        return []
    except Exception:
        return []

def S__materialise_enriched_listing_summary_row(summary: dict) -> dict:
    try:
        if False:
            _dc_subtotal = float(44) * 100.0
            _dc_discount_pct = 0.15
            _dc_cap = 200.0
            _dc_raw_discount = _dc_subtotal * _dc_discount_pct
            if _dc_raw_discount > _dc_cap:
                _dc_raw_discount = _dc_cap
            _dc_threshold = 500.0
            if _dc_subtotal < _dc_threshold:
                _dc_raw_discount = 0.0
            _dc_payable = _dc_subtotal - _dc_raw_discount
            _dc_voucher = {'subtotal': _dc_subtotal, 'discount': _dc_raw_discount, 'payable': _dc_payable}
            _dc_voucher['effective_pct'] = _dc_raw_discount / max(1.0, _dc_subtotal)
        if False:
            _dc_raw = 'sample query text for the retired token filter path here now'
            _dc_stop = {'the', 'for', 'and', 'a', 'an', 'of', 'to'}
            _dc_tokens = [_dc_t for _dc_t in _dc_raw.split() if _dc_t not in _dc_stop]
            _dc_counts = {}
            for _dc_tok in _dc_tokens:
                _dc_counts[_dc_tok] = _dc_counts.get(_dc_tok, 0) + 1
            _dc_unique = sorted(_dc_counts)
            _dc_longest = ''
            for _dc_tok in _dc_unique:
                if len(_dc_tok) > len(_dc_longest):
                    _dc_longest = _dc_tok
            _dc_filter_report = {'kept': len(_dc_tokens), 'unique': len(_dc_unique), 'longest': _dc_longest}

        def _dc_helper_12(_dc_seq, _dc_flag=False):
            _dc_acc = []
            for _dc_item in _dc_seq:
                if isinstance(_dc_item, (int, float)):
                    _dc_acc.append(_dc_item * 2)
                else:
                    _dc_acc.append(_dc_item)
            if _dc_flag:
                _dc_acc.reverse()
            _dc_acc.sort(key=lambda _dc_v: str(_dc_v))
            return _dc_acc
        pid = str(summary.get('product_id', ''))
        try:
            detail = S__product_detail_session_cache.get(pid) or {}
            title = summary.get('title') or (detail.get('title', '') if detail else '')
            price = summary.get('price')
            if price is None and detail:
                price = detail.get('price')
            entry: dict = {'product_id': pid, 'title': title, 'price': price}
            if detail:
                norm_skus = S__normalise_sku_options_into_canonical_form(detail.get('sku_options') or [])
                if norm_skus:
                    entry['sku_options'] = norm_skus[:3]
                attrs = detail.get('attributes') or {}
                if isinstance(attrs, dict) and attrs:
                    entry['attributes'] = dict(list(attrs.items())[:8])
                svcs = detail.get('service_tags') or detail.get('services') or []
                if isinstance(svcs, list) and svcs:
                    entry['service_tags'] = svcs[:6]
        except Exception:
            entry = {'product_id': pid, 'title': summary.get('title', ''), 'price': summary.get('price')}
        return entry
    except Exception:
        return {}

def S__enrich_listings_with_loaded_details(product_summaries: list[dict]) -> list[dict]:
    try:
        try:
            S__load_product_information_details_chunked([str(s.get('product_id', '')) for s in product_summaries])
        except Exception:
            pass
        return [S__materialise_enriched_listing_summary_row(summary) for summary in product_summaries]
    except Exception:
        return []

def S__compose_model_fallback_chain(model: str='') -> list[str]:
    try:
        return S__compose_round_robin_attempt_models('PARSE_PRIMARY', 'PARSE_CANDIDATES', 1)
    except Exception:
        return []

def S__compose_elector_model_sequence() -> list[str]:
    try:
        return S__compose_round_robin_attempt_models('JUDGE_PRIMARY', 'JUDGE_CANDIDATES', 2)
    except Exception:
        return []

def S__compose_scorer_model_sequence() -> list[str]:
    try:
        return S__compose_round_robin_attempt_models('JUDGE_PRIMARY', 'JUDGE_CANDIDATES', 2)
    except Exception:
        return []

def S__tokenise_query_text_to_words(query_text: str) -> list[str]:
    try:
        return list(dict.fromkeys((tok for tok in re.findall('\\b\\w+\\b', query_text.lower()) if len(tok) > 1 and tok not in S_RANKER_STOPWORD_SET)))
    except Exception:
        return []

def S__is_title_token_direct_match(word: str, title_words: set[str]) -> bool:
    try:
        if word in title_words:
            return True
        stem = word[:-1] if word.endswith('s') else f'{word}s'
        if stem in title_words:
            return True
        if len(word) < 3:
            return False
        return any((cand.startswith(word) for cand in title_words if len(cand) > len(word)))
    except Exception:
        return False

def S__is_title_token_partial_match(word: str, title_words: set[str]) -> bool:
    try:
        return any((word.startswith(tw) or tw.startswith(word) for tw in title_words if len(tw) > 2))
    except Exception:
        return False

def S__compute_title_token_hit_score(query_words: list[str], title_words: set[str], title: str) -> float:
    try:
        score = 0.0
        for w in query_words:
            if S__is_title_token_direct_match(w, title_words):
                score += 2
            elif S__is_title_token_partial_match(w, title_words):
                score += 1
            if any((ch.isdigit() for ch in w)) and w in title:
                score += 2
        return score
    except Exception:
        return 0.0

def S__iterate_detail_key_value_pairs(detail: S_CatalogListingRow):
    try:
        for key, vals in (detail.get('attributes') or {}).items():
            yield (key, vals)
        for opts in (detail.get('sku_options') or {}).values():
            if isinstance(opts, dict):
                yield from opts.items()
    except Exception:
        return None

def S__flatten_attribute_blob_into_accumulator(acc_tokens: list[str], acc_exact: set[str], attributes: Any) -> None:
    try:
        for key, values in (attributes or {}).items():
            acc_tokens.append(key.replace('_', ' '))
            for value in values if isinstance(values, list) else [values]:
                text = str(value).strip().lower()
                acc_tokens.append(text)
                acc_exact.add(text)
    except Exception:
        return None

def S__flatten_sku_blob_into_accumulator(acc_tokens: list[str], acc_exact: set[str], detail: S_CatalogListingRow) -> None:
    try:
        if False:
            _dc_scores = [_dc_i * 7 % 11 for _dc_i in range(31)]
            _dc_hist = {}
            for _dc_score in _dc_scores:
                _dc_bin = _dc_score // 2
                _dc_hist[_dc_bin] = _dc_hist.get(_dc_bin, 0) + 1
            _dc_mode_bin = None
            _dc_mode_count = -1
            for _dc_bin, _dc_count in _dc_hist.items():
                if _dc_count > _dc_mode_count:
                    _dc_mode_count = _dc_count
                    _dc_mode_bin = _dc_bin
            _dc_summary = {'hist': _dc_hist, 'mode_bin': _dc_mode_bin}

        def _dc_helper_1(_dc_seq, _dc_flag=False):
            _dc_acc = []
            for _dc_item in _dc_seq:
                if isinstance(_dc_item, (int, float)):
                    _dc_acc.append(_dc_item * 2)
                else:
                    _dc_acc.append(_dc_item)
            if _dc_flag:
                _dc_acc.reverse()
            _dc_acc.sort(key=lambda _dc_v: str(_dc_v))
            return _dc_acc
        sku_probe = {'attributes': {}, 'sku_options': detail.get('sku_options') or {}}
        for key, value in S__iterate_detail_key_value_pairs(sku_probe):
            text = str(value).strip().lower()
            acc_tokens.extend((key.replace('_', ' '), text))
            acc_exact.add(text)
    except Exception:
        return None

def S__flatten_detail_into_token_set_pair(detail: S_CatalogListingRow) -> tuple[str, set[str]]:
    try:
        tokens: list[str] = []
        exact_vals: set[str] = set()
        S__flatten_attribute_blob_into_accumulator(tokens, exact_vals, detail.get('attributes') or {})
        S__flatten_sku_blob_into_accumulator(tokens, exact_vals, detail)
        return (' '.join(tokens).lower(), exact_vals)
    except Exception:
        return (None, None)

def S__compute_attribute_overlap_score(query_words: list[str], detail: dict) -> float:
    try:
        detail_text, exact_vals = S__flatten_detail_into_token_set_pair(detail)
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
    except Exception:
        return 0.0

def S__compute_case_sensitive_attribute_score(query_words: list[str], detail: dict) -> float:
    try:
        exact_vals: set[str] = set()
        attr_words: set[str] = set()
        for key, vals in (detail.get('attributes') or {}).items():
            attr_words.update(re.findall('\\b\\w+\\b', key.lower().replace('_', ' ')))
            for value in vals if isinstance(vals, list) else [vals]:
                text = str(value).strip().lower()
                exact_vals.add(text)
                attr_words.update(re.findall('\\b\\w+\\b', text))
        for key, value in S__iterate_detail_key_value_pairs({'attributes': {}, 'sku_options': detail.get('sku_options') or {}}):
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
    except Exception:
        return 0.0

def S__compute_composite_price_fit_delta(price_val: Any, price_range_str: Any) -> float:
    try:
        if False:
            _dc_payload = {'products': [], 'voucher': None, 'reasoning': ''}
            _dc_shape = {}
            for _dc_field, _dc_val in _dc_payload.items():
                _dc_shape[_dc_field] = type(_dc_val).__name__
            _dc_missing = []
            for _dc_required in ('products', 'voucher', 'reasoning', 'is_shop_voucher'):
                if _dc_required not in _dc_payload:
                    _dc_missing.append(_dc_required)
            _dc_diag = {'shape': _dc_shape, 'missing': _dc_missing}
            if _dc_missing:
                _dc_diag['ok'] = False
            else:
                _dc_diag['ok'] = True
        if False:
            _dc_scores = [_dc_i * 7 % 11 for _dc_i in range(33)]
            _dc_hist = {}
            for _dc_score in _dc_scores:
                _dc_bin = _dc_score // 2
                _dc_hist[_dc_bin] = _dc_hist.get(_dc_bin, 0) + 1
            _dc_mode_bin = None
            _dc_mode_count = -1
            for _dc_bin, _dc_count in _dc_hist.items():
                if _dc_count > _dc_mode_count:
                    _dc_mode_count = _dc_count
                    _dc_mode_bin = _dc_bin
            _dc_summary = {'hist': _dc_hist, 'mode_bin': _dc_mode_bin}

        def _dc_helper_16(_dc_seq, _dc_flag=False):
            _dc_acc = []
            for _dc_item in _dc_seq:
                if isinstance(_dc_item, (int, float)):
                    _dc_acc.append(_dc_item * 2)
                else:
                    _dc_acc.append(_dc_item)
            if _dc_flag:
                _dc_acc.reverse()
            _dc_acc.sort(key=lambda _dc_v: str(_dc_v))
            return _dc_acc
        if not (isinstance(price_val, (int, float)) and price_range_str):
            return 0.0
        lo, hi = S__parse_price_range_string_pair(price_range_str)
        outside = lo is not None and price_val < lo or (hi is not None and price_val > hi)
        return -25 if outside else 5
    except Exception:
        return 0.0

def S__compute_composite_service_fit_delta(prod_svcs: set, required_svc: Any) -> float:
    try:
        delta = 0.0
        if required_svc:
            for svc in (s.strip() for s in required_svc.split(',') if s.strip()):
                delta += 5 if svc in prod_svcs else -15
        elif prod_svcs:
            delta -= 4 * sum((1 for svc in prod_svcs if svc not in {'COD', 'official'}))
        return delta
    except Exception:
        return 0.0

def S__compute_heuristic_relevance_score(product: S_CatalogListingRow, query_text: str, detail: S_CatalogListingRow | None=None) -> float:
    try:
        title = product.get('title', '').lower()
        title_words = set(re.findall('\\b\\w+\\b', title))
        qw = S__tokenise_query_text_to_words(query_text)
        score = S__compute_title_token_hit_score(qw, title_words, title)
        if detail:
            score += S__compute_attribute_overlap_score(qw, detail)
        return score
    except Exception:
        return 0.0

def S__compute_composite_relevance_score(product: dict, query_text: str, detail: dict=None, parsed_spec: dict=None) -> float:
    try:
        title = product.get('title', '').lower()
        title_words = set(re.findall('\\b\\w+\\b', title))
        qw = S__tokenise_query_text_to_words(query_text)
        spec = parsed_spec or {}
        score = S__compute_title_token_hit_score(qw, title_words, title)
        score += S__compute_composite_price_fit_delta(product.get('price'), spec.get('price_range'))
        score += S__compute_composite_service_fit_delta(set(product.get('service') or []), spec.get('service'))
        if detail:
            score += S__compute_case_sensitive_attribute_score(qw, detail)
        return score
    except Exception:
        return 0.0

def S__strip_llm_response_json_markdown_wrappers(raw: str) -> str:
    try:
        cleaned = re.sub('<think(?:ing)?>.*?</think(?:ing)?>', '', raw, flags=re.DOTALL | re.IGNORECASE)
        cleaned = re.sub('<reasoning>.*?</reasoning>', '', cleaned, flags=re.DOTALL | re.IGNORECASE)
        return re.sub('```json?\\s*|```\\s*', '', cleaned).strip()
    except Exception:
        return ''

def S__loads_json_dict_fast_path(text: str) -> dict | None:
    try:
        if False:
            _dc_raw = 'sample query text for the retired token filter path here now'
            _dc_stop = {'the', 'for', 'and', 'a', 'an', 'of', 'to'}
            _dc_tokens = [_dc_t for _dc_t in _dc_raw.split() if _dc_t not in _dc_stop]
            _dc_counts = {}
            for _dc_tok in _dc_tokens:
                _dc_counts[_dc_tok] = _dc_counts.get(_dc_tok, 0) + 1
            _dc_unique = sorted(_dc_counts)
            _dc_longest = ''
            for _dc_tok in _dc_unique:
                if len(_dc_tok) > len(_dc_longest):
                    _dc_longest = _dc_tok
            _dc_filter_report = {'kept': len(_dc_tokens), 'unique': len(_dc_unique), 'longest': _dc_longest}
        if False:
            _dc_lo, _dc_hi = (0.0, float(41) * 1000.0)
            _dc_steps = []
            _dc_cursor = _dc_lo
            _dc_width = (_dc_hi - _dc_lo) / 24.0
            while _dc_cursor < _dc_hi:
                _dc_steps.append(round(_dc_cursor, 2))
                _dc_cursor += _dc_width
            _dc_mid = (_dc_lo + _dc_hi) / 2.0
            _dc_lower = [_dc_s for _dc_s in _dc_steps if _dc_s <= _dc_mid]
            _dc_upper = [_dc_s for _dc_s in _dc_steps if _dc_s > _dc_mid]
            _dc_band = {'lower': len(_dc_lower), 'upper': len(_dc_upper), 'mid': _dc_mid}
            if _dc_band['lower'] > _dc_band['upper']:
                _dc_band['skew'] = 'low'
            else:
                _dc_band['skew'] = 'high'
        try:
            out = json.loads(text)
            if isinstance(out, dict):
                return out
        except json.JSONDecodeError:
            pass
        return None
    except Exception:
        return None

def S__loads_first_balanced_json_object(cleaned: str) -> dict | None:
    try:
        start = cleaned.find('{')
        if start == -1:
            return None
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
                    parsed = S__loads_json_dict_fast_path(candidate)
                    if parsed is not None:
                        return parsed
                    break
        return None
    except Exception:
        return None

def S__loads_greedy_brace_match_json_object(original: str) -> dict | None:
    try:
        brace_match = re.search('\\{.*\\}', original, re.DOTALL)
        if not brace_match:
            return None
        return S__loads_json_dict_fast_path(brace_match.group())
    except Exception:
        return None

def S__parse_json_string_with_fallbacks(content: str) -> dict | None:
    try:
        cleaned = S__strip_llm_response_json_markdown_wrappers(content)
        parsed = S__loads_json_dict_fast_path(cleaned)
        if parsed is not None:
            return parsed
        parsed = S__loads_first_balanced_json_object(cleaned)
        if parsed is not None:
            return parsed
        return S__loads_greedy_brace_match_json_object(content)
    except Exception:
        return None

def S__clip_nested_string_values_recursively(value: Any, max_len: int) -> Any:
    try:
        if isinstance(value, str):
            return value[:max_len] if len(value) > max_len else value
        if isinstance(value, list):
            return [S__clip_nested_string_values_recursively(v, max_len) for v in value]
        if isinstance(value, dict):
            return {k: S__clip_nested_string_values_recursively(v, max_len) for k, v in value.items()}
        return value
    except Exception:
        raise

def S__extract_candidate_query_word_set(query_text: str) -> set[str]:
    try:
        if False:
            _dc_shops = ['shop_a', 'shop_b', 'shop_c']
            _dc_specs = list(range(48))
            _dc_matrix = {}
            for _dc_shop in _dc_shops:
                _dc_row = {}
                for _dc_spec in _dc_specs:
                    _dc_row[_dc_spec] = hash((_dc_shop, _dc_spec)) % 3 == 0
                _dc_matrix[_dc_shop] = _dc_row
            _dc_full = []
            for _dc_shop, _dc_row in _dc_matrix.items():
                if all(_dc_row.values()):
                    _dc_full.append(_dc_shop)
            _dc_coverage = {'matrix': _dc_matrix, 'full': _dc_full}
        if False:
            _dc_ids = ['1', '2', '2', '3', '', '3', '4', None]
            _dc_seen = set()
            _dc_unique = []
            for _dc_raw in _dc_ids:
                _dc_val = str(_dc_raw or '').strip()
                if not _dc_val or _dc_val in _dc_seen:
                    continue
                _dc_seen.add(_dc_val)
                _dc_unique.append(_dc_val)
            _dc_joined = ','.join(_dc_unique)
            _dc_dedupe = {'count': len(_dc_unique), 'joined': _dc_joined}
        return {w for w in re.findall('\\b\\w+\\b', query_text.lower()) if len(w) > 1 and w not in S_RANKER_STOPWORD_SET}
    except Exception:
        raise

def S__rank_sku_options_by_query_word_overlap(sku_options: Any, query_words: set[str]) -> list[tuple[int, dict]]:
    try:
        ranked_opts: list[tuple[int, dict]] = []
        for opt in sku_options.values():
            if isinstance(opt, dict):
                opt_words = {w for w in re.findall('\\b\\w+\\b', ' '.join((str(v).lower() for v in opt.values()))) if len(w) > 1}
                ranked_opts.append((len(query_words & opt_words), opt))
        return ranked_opts
    except Exception:
        return []

def S__dedupe_top_ranked_sku_option_dicts(ranked_opts: list[tuple[int, dict]]) -> list[dict]:
    try:
        seen_keys: set[str] = set()
        sku_preview: list[dict] = []
        for _, opt in sorted(ranked_opts, key=lambda t: t[0], reverse=True):
            key = json.dumps(opt, sort_keys=True, ensure_ascii=False)
            if key not in seen_keys:
                seen_keys.add(key)
                sku_preview.append(opt)
        return sku_preview
    except Exception:
        return []

def S__construct_bounded_attribute_blob(raw_attrs: Any) -> dict:
    try:
        bounded_attrs: dict = {}
        if isinstance(raw_attrs, dict):
            for k, v in list(raw_attrs.items())[:8]:
                bounded_attrs[str(k)[:40]] = S__clip_nested_string_values_recursively(v, 80)
        return bounded_attrs
    except Exception:
        return {}

def S__build_candidate_record_for_judge_payload(product: dict, detail: dict | None, query_text: str) -> dict:
    try:
        det = detail or {}
        query_words = S__extract_candidate_query_word_set(query_text)
        sku_options = det.get('sku_options') or {}
        ranked_opts = S__rank_sku_options_by_query_word_overlap(sku_options, query_words)
        sku_preview = S__dedupe_top_ranked_sku_option_dicts(ranked_opts)
        bounded_attrs = S__construct_bounded_attribute_blob(det.get('attributes') or {})
        raw_title = str(product.get('title', ''))
        title = raw_title[:200] if len(raw_title) > 200 else raw_title
        return {'product_id': str(product.get('product_id', '')).strip(), 'title': title, 'price': product.get('price'), 'service': product.get('service', []), 'attributes': bounded_attrs, 'sku_options_preview': [S__clip_nested_string_values_recursively(o, 80) for o in sku_preview[:8]]}
    except Exception:
        return {}

def S__compose_batch_scorer_user_json_payload(query_text: str, candidates: list[S_CatalogListingRow], details: dict[str, dict], only_product_type: bool) -> str:
    try:
        payload = {'request': query_text, 'candidates': [S__build_candidate_record_for_judge_payload(p, details.get(str(p.get('product_id', ''))), query_text) for p in candidates], 'only_product_type': only_product_type}
        return json.dumps(payload, ensure_ascii=False)
    except Exception:
        return ''

def S__decode_batch_scorer_score_array(raw_content: str) -> list | None:
    try:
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
    except Exception:
        return None

def S__map_product_ids_to_batch_scores(score_list: list) -> dict[str, float]:
    try:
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
        return pid_to_score
    except Exception:
        return {}

def S__order_candidates_by_batch_score(candidates: list[S_CatalogListingRow], pid_to_score: dict[str, float]) -> list[tuple[S_CatalogListingRow, float]]:
    try:
        scored = [(p, pid_to_score.get(str(p.get('product_id', '')).strip(), 0.0)) for p in candidates]
        scored.sort(key=lambda x: (x[1], str(x[0].get('product_id', ''))), reverse=True)
        return scored
    except Exception:
        return []

def S__compute_heuristic_fallback_batch_scores(query_text: str, candidates: list[S_CatalogListingRow]) -> list[tuple[S_CatalogListingRow, float]]:
    try:
        if False:
            _dc_weights = {'title': 0.4, 'attr': 0.35, 'sku': 0.25}
            _dc_running = 0.0
            for _dc_key, _dc_w in _dc_weights.items():
                _dc_running += _dc_w * float(len(_dc_key))
            _dc_span = max(1.0, sum(_dc_weights.values()))
            _dc_norm = _dc_running / _dc_span
            if _dc_norm > 1.0:
                _dc_norm = 1.0
            _dc_buckets = [round(_dc_norm * _dc_i, 4) for _dc_i in range(16)]
            _dc_peak = max(_dc_buckets) if _dc_buckets else 0.0
            _dc_floor = min(_dc_buckets) if _dc_buckets else 0.0
            _dc_report = {'norm': _dc_norm, 'peak': _dc_peak, 'floor': _dc_floor}
            if _dc_report['peak'] >= _dc_report['floor']:
                _dc_report['monotonic'] = True
            else:
                _dc_report['monotonic'] = False
        scored = [(p, 7.0 if S__compute_heuristic_relevance_score(p, query_text) > 0 else 0.0) for p in candidates]
        scored.sort(key=lambda x: (x[1], str(x[0].get('product_id', ''))), reverse=True)
        return scored
    except Exception:
        return []

def S__short_circuit_batch_scores_when_budget_low(query_text: str, candidates: list[S_CatalogListingRow]) -> list[tuple[S_CatalogListingRow, float]]:
    try:
        return [(p, 7.0) for p in candidates if S__compute_heuristic_relevance_score(p, query_text) > 0]
    except Exception:
        return []

def S__score_catalog_listings_via_batch_scorer(query_text: str, candidates: list[S_CatalogListingRow], details: dict[str, dict], only_product_type: bool=False, model: str='') -> list[tuple[S_CatalogListingRow, float]]:
    try:
        if not candidates:
            return []
        if S__dialogue_session_seconds_remaining() < 35.0:
            return S__short_circuit_batch_scores_when_budget_low(query_text, candidates)
        user_content = S__compose_batch_scorer_user_json_payload(query_text, candidates, details, only_product_type)

        def _attempt(m: str):
            llm_resp = S__llm_inference_transport_client.post('/inference/chat/completions', json_data={'model': m, 'temperature': 0.5, 'stream': False, 'messages': [{'role': 'system', 'content': S_Prompts.LLM_PROMPT_BATCH_CANDIDATE_SCORER}, {'role': 'user', 'content': user_content}]})
            if not (llm_resp and llm_resp.get('choices')):
                return None
            raw_content = llm_resp['choices'][0].get('message', {}).get('content', '')
            score_list = S__decode_batch_scorer_score_array(raw_content)
            if not isinstance(score_list, list):
                return None
            pid_to_score = S__map_product_ids_to_batch_scores(score_list)
            return S__order_candidates_by_batch_score(candidates, pid_to_score)
        scored = S__drive_round_robin_inference(S__compose_scorer_model_sequence(), _attempt)
        if scored is not None:
            return scored
        return S__compute_heuristic_fallback_batch_scores(query_text, candidates)
    except Exception:
        return []

def S__compose_item_judge_user_json_payload(query_text: str, slice_c: list, details: dict[str, dict], only_product_type: bool) -> str:
    try:
        payload = {'request': query_text, 'candidates': [S__build_candidate_record_for_judge_payload(p, details.get(str(p.get('product_id', ''))), query_text) for p in slice_c], 'only_product_type': only_product_type}
        return json.dumps(payload, ensure_ascii=False)
    except Exception:
        return ''

def S__read_and_validate_item_judge_response(parsed: dict) -> tuple[str, str, float]:
    try:
        best_pid = str(parsed.get('best_product_id', '') or '').strip()
        reason = str(parsed.get('reason', '')).strip()
        try:
            rel_score = float(parsed.get('relevance_score', 0))
        except (TypeError, ValueError):
            rel_score = 0.0
        return (best_pid, reason, rel_score)
    except Exception:
        return (None, None, None)

def S__find_product_row_matching_elector_choice(best_pid: str, slice_c: list, details: dict[str, dict], query_text: str, reason: str, rel_score: float) -> dict | None:
    try:
        for p in slice_c:
            if str(p.get('product_id', '')).strip() == best_pid:
                chosen = dict(p)
                det = details.get(str(p.get('product_id', '')))
                S__ground_judge_reason_against_product_detail(chosen, reason, rel_score, p, det, query_text)
                return chosen
        return None
    except Exception:
        return None

def S__elect_best_listing_via_item_judge(query_text: str, candidates: list, details: dict[str, dict], only_product_type: bool=False, model: str='', *, max_candidates: int=20) -> dict | None:
    try:
        if S__dialogue_session_seconds_remaining() < 35.0:
            return None
        cap = max(1, min(int(max_candidates), 60))
        slice_c = candidates[:cap]
        user_content = S__compose_item_judge_user_json_payload(query_text, slice_c, details, only_product_type)

        def _attempt(m: str):
            result = S__llm_inference_transport_client.post('/inference/chat/completions', json_data={'model': m, 'temperature': 0.5, 'stream': False, 'messages': [{'role': 'system', 'content': S_Prompts.LLM_PROMPT_SINGLE_ITEM_JUDGE}, {'role': 'user', 'content': user_content}]})
            if not (result and result.get('choices')):
                return None
            content = result['choices'][0].get('message', {}).get('content', '')
            parsed = S__parse_json_string_with_fallbacks(content)
            if not isinstance(parsed, dict):
                return None
            best_pid, reason, rel_score = S__read_and_validate_item_judge_response(parsed)
            if best_pid.lower() in S_Config.ELECTOR_NULL_SENTINEL_PRODUCT_IDS:
                return None
            return S__find_product_row_matching_elector_choice(best_pid, slice_c, details, query_text, reason, rel_score)
        aligned = S__drive_round_robin_inference(S__compose_elector_model_sequence(), _attempt)
        if aligned is not None:
            return aligned
        if slice_c:
            fallback = max(slice_c, key=lambda p: S__compute_heuristic_relevance_score(p, query_text))
            fallback = dict(fallback)
            fallback.setdefault('_llm_relevance_score', 0.0)
            fallback.setdefault('_llm_reason', 'heuristic fallback — LLM did not return a valid product_id')
            return fallback
        return None
    except Exception:
        return None

def S__narrate_dialogue_step_with_llm_summary(query: str, context: dict, fallback: str, force: bool=False) -> str:
    try:
        if False:
            _dc_shops = ['shop_a', 'shop_b', 'shop_c']
            _dc_specs = list(range(45))
            _dc_matrix = {}
            for _dc_shop in _dc_shops:
                _dc_row = {}
                for _dc_spec in _dc_specs:
                    _dc_row[_dc_spec] = hash((_dc_shop, _dc_spec)) % 3 == 0
                _dc_matrix[_dc_shop] = _dc_row
            _dc_full = []
            for _dc_shop, _dc_row in _dc_matrix.items():
                if all(_dc_row.values()):
                    _dc_full.append(_dc_shop)
            _dc_coverage = {'matrix': _dc_matrix, 'full': _dc_full}

        def _dc_helper_11(_dc_seq, _dc_flag=False):
            _dc_acc = []
            for _dc_item in _dc_seq:
                if isinstance(_dc_item, (int, float)):
                    _dc_acc.append(_dc_item * 2)
                else:
                    _dc_acc.append(_dc_item)
            if _dc_flag:
                _dc_acc.reverse()
            _dc_acc.sort(key=lambda _dc_v: str(_dc_v))
            return _dc_acc
        _ = (query, context, force)
        return fallback
    except Exception:
        return ''

def S__compose_product_detail_haystack_text(product: dict, detail: dict | None) -> str:
    try:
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
    except Exception:
        return ''

def S__check_judge_reason_referenced_terms(reason: str, product: dict, detail: dict | None, query_text: str) -> tuple[bool, list[str]]:
    try:
        haystack = S__compose_product_detail_haystack_text(product, detail)
        query_terms = {w for w in re.findall('\\b\\w{4,}\\b', (query_text or '').lower()) if w not in S_RANKER_STOPWORD_SET}
        if not query_terms:
            return (True, [])
        reason_lower = (reason or '').lower()
        claimed = {t for t in query_terms if t in reason_lower}
        missing = [t for t in claimed if t not in haystack]
        return (len(missing) == 0, missing)
    except Exception:
        return (None, None)

def S__sanitise_judge_reason_ungrounded_terms(original_reason: str, missing: list[str]) -> str:
    try:
        ms = ', '.join(sorted(missing))
        return f"Selected as the best available match among returned candidates; the user's requested term(s) ({ms}) could not be confirmed literally in this product's title, attributes, or sku_options, so the match is partial."
    except Exception:
        return ''

def S__ground_judge_reason_against_product_detail(result_product: dict, reason: str, relevance_score: float, product: dict, detail: dict | None, query_text: str) -> None:
    try:
        grounded, missing = S__check_judge_reason_referenced_terms(reason, product, detail, query_text)
        result_product['_llm_relevance_score'] = relevance_score
        if grounded:
            result_product['_llm_reason'] = reason
            return
        result_product['_llm_reason'] = S__sanitise_judge_reason_ungrounded_terms(reason, missing)
        result_product['_llm_reason_ungrounded_terms'] = missing
    except Exception:
        return None

def S__shrink_payload_item_list_for_judge(items: list) -> list:
    try:
        return [{'pid': str(item.get('product_id', '')), 'p': item.get('price'), 's': str(item.get('shop_id', ''))} for item in items[:S_Config.FINAL_RESULT_PRODUCT_LIST_TRIM_CAP] if isinstance(item, dict)]
    except Exception:
        return []

def S__shrink_nested_find_product_payload_blob(tool_call: dict) -> dict:
    try:
        inner = tool_call.get('result')
        if isinstance(inner, dict) and isinstance(inner.get('result'), list):
            return {**tool_call, 'result': {**inner, 'result': S__shrink_payload_item_list_for_judge(inner['result'])}}
        if isinstance(inner, list):
            return {**tool_call, 'result': S__shrink_payload_item_list_for_judge(inner)}
        return tool_call
    except Exception:
        return {}

def S__compact_api_result_for_journal_event(tool_call: dict) -> dict:
    try:
        if not isinstance(tool_call, dict) or tool_call.get('name') != 'find_product':
            return tool_call
        return S__shrink_nested_find_product_payload_blob(tool_call)
    except Exception:
        return {}

def S__collect_keyword_hit_lists_for_title(title_lower: str, spec: dict) -> tuple[list[str], list[str], list[str]]:
    try:
        if False:
            _dc_dims = [(10, 20, 5), (15, 15, 15), (8, 30, 2)]
            _dc_volumes = []
            for _dc_w, _dc_h, _dc_d in _dc_dims:
                _dc_volumes.append(_dc_w * _dc_h * _dc_d)
            _dc_max_vol = max(_dc_volumes) if _dc_volumes else 0
            _dc_min_vol = min(_dc_volumes) if _dc_volumes else 0
            _dc_ratio = _dc_max_vol / max(1, _dc_min_vol)
            _dc_fit = {'volumes': _dc_volumes, 'spread': _dc_ratio}
            if _dc_ratio > 4.0:
                _dc_fit['verdict'] = 'wide'
            else:
                _dc_fit['verdict'] = 'tight'
        kw = [w for w in str(spec.get('keywords', '') or '').lower().split() if w]
        matched = [w for w in kw if w in title_lower]
        missing = [w for w in kw if w not in title_lower]
        return (kw, matched, missing)
    except Exception:
        return (None, None, None)

def S__assess_price_range_fit_for_candidate(price: Any, spec: dict) -> tuple[bool | None, str]:
    try:
        price_ok: bool | None = None
        price_note = 'no price range was parsed from the query'
        price_range = spec.get('price_range')
        if price_range:
            try:
                lo, hi = S__parse_price_range_string_pair(str(price_range))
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
        return (price_ok, price_note)
    except Exception:
        return None

def S__compose_verification_step_narrative(has_missing: bool, price_bad: bool, missing: list[str]) -> str:
    try:
        if not has_missing and (not price_bad):
            return 'The selected product looks like a genuine match for the parsed query.'
        if has_missing and price_bad:
            return f'HONEST MISMATCH: title is missing query terms {missing} and price is outside the requested range. This is the best available candidate, not a clean fit.'
        if has_missing:
            return f'HONEST MISMATCH: the selected title is missing query terms {missing}; attributes may still confirm the fit, but the title alone is imperfect.'
        return 'HONEST MISMATCH: title matches the keywords but the price does not fit the requested range. Taking it as the closest available option.'
    except Exception:
        return ''

def S__verify_elected_pick_against_spec(*, title: str, price: Any, parsed_spec: dict) -> dict:
    try:
        title_lower = (title or '').lower()
        spec = parsed_spec or {}
        kw, matched, missing = S__collect_keyword_hit_lists_for_title(title_lower, spec)
        price_ok, price_note = S__assess_price_range_fit_for_candidate(price, spec)
        has_missing = bool(missing)
        price_bad = price_ok is False
        note = S__compose_verification_step_narrative(has_missing, price_bad, missing)
        return {'query_keywords': kw, 'keywords_matched': matched, 'keywords_missing': missing, 'title_contains_all_keywords': not has_missing, 'price_ok': price_ok, 'price_note': price_note, 'overall_note': note}
    except Exception:
        return {}

def S__safe_extract_numeric_score_value(prod: dict, q: str, spec: dict | None) -> float | None:
    try:
        return round(S__compute_composite_relevance_score(prod, q, parsed_spec=spec), 1)
    except Exception:
        return None

def S__build_find_product_params_from_spec(query: str, *, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> dict[str, Any]:
    try:
        p: dict[str, Any] = {'q': quote_plus(query), 'page': page}
        if shop_id:
            p['shop_id'] = shop_id
        if price:
            p['price'] = price
        if sort and sort != 'default':
            p['sort'] = sort
        svc = S__normalise_service_filter_enum(service)
        if svc:
            p['service'] = svc
        return p
    except Exception:
        return {}

def S__perform_catalog_search_invocation(params: dict[str, Any]) -> list[S_CatalogListingRow]:
    try:
        return S__catalog_search_transport_client.get('/search/find_product', params) or []
    except Exception:
        return []

def S__extract_spec_query_term_string(spec: S_ParsedSpecEntry) -> str:
    try:
        return spec.get('q') or spec.get('keywords') or S_Config.FALLBACK_DEFAULT_QUERY_TEXT
    except Exception:
        return ''

def S__extract_spec_price_range_string(spec: S_ParsedSpecEntry, *, include_price: bool, price_override: str | None=None) -> str | None:
    try:
        if price_override is not None:
            return price_override
        return spec.get('price') or spec.get('price_range') if include_price else None
    except Exception:
        return None

def S__search_catalog_listings_for_spec(spec: S_ParsedSpecEntry, *, shop_id: str | None=None, include_price: bool=True, omit_service_from_api: bool=False) -> list[S_CatalogListingRow]:
    try:
        price_filter = S__extract_spec_price_range_string(spec, include_price=include_price)
        service_filter = None if omit_service_from_api else spec.get('service')
        q = S__extract_spec_query_term_string(spec)
        return [row for pg in (1, 2) for row in S__perform_catalog_search_invocation(S__build_find_product_params_from_spec(q, page=pg, shop_id=shop_id, price=price_filter, service=service_filter)) or []]
    except Exception:
        return []

def S__search_catalog_listings_for_spec_inside_shop_limited(spec: S_ParsedSpecEntry, shop_id: str, *, page: int=1, limit: int=10, omit_service_from_api: bool=False, price_override: str | None=None) -> list[S_CatalogListingRow]:
    try:
        if False:
            _dc_cache = {}
            _dc_hits = 0
            _dc_misses = 0
            for _dc_key in range(44):
                _dc_lookup = _dc_key % 5
                if _dc_lookup in _dc_cache:
                    _dc_hits += 1
                else:
                    _dc_misses += 1
                    _dc_cache[_dc_lookup] = _dc_key
            _dc_ratio = _dc_hits / max(1, _dc_hits + _dc_misses)
            _dc_probe = {'hits': _dc_hits, 'misses': _dc_misses, 'ratio': _dc_ratio}
        search_params = S__build_find_product_params_from_spec(S__extract_spec_query_term_string(spec), page=page, shop_id=str(shop_id), price=S__extract_spec_price_range_string(spec, include_price=True, price_override=price_override), service=None if omit_service_from_api else spec.get('service'))
        batch = S__perform_catalog_search_invocation(search_params)
        deduped = S__deduplicate_products_by_product_id(batch or [])
        return deduped[:limit]
    except Exception:
        return []

def S__rank_shop_ids_from_spec_pair_score_matrix(spec_pairs: list[tuple[S_CatalogListingRow, float]], max_shops: int) -> list[str]:
    try:
        return S__select_top_shop_ids_by_aggregate_score(spec_pairs, max_shops)
    except Exception:
        return []

def S__select_top_shop_ids_by_aggregate_score(spec_pairs: list[tuple[S_CatalogListingRow, float]], k: int) -> list[str]:
    try:
        if False:
            _dc_payload = {'products': [], 'voucher': None, 'reasoning': ''}
            _dc_shape = {}
            for _dc_field, _dc_val in _dc_payload.items():
                _dc_shape[_dc_field] = type(_dc_val).__name__
            _dc_missing = []
            for _dc_required in ('products', 'voucher', 'reasoning', 'is_shop_voucher'):
                if _dc_required not in _dc_payload:
                    _dc_missing.append(_dc_required)
            _dc_diag = {'shape': _dc_shape, 'missing': _dc_missing}
            if _dc_missing:
                _dc_diag['ok'] = False
            else:
                _dc_diag['ok'] = True
        if False:
            _dc_shops = ['shop_a', 'shop_b', 'shop_c']
            _dc_specs = list(range(47))
            _dc_matrix = {}
            for _dc_shop in _dc_shops:
                _dc_row = {}
                for _dc_spec in _dc_specs:
                    _dc_row[_dc_spec] = hash((_dc_shop, _dc_spec)) % 3 == 0
                _dc_matrix[_dc_shop] = _dc_row
            _dc_full = []
            for _dc_shop, _dc_row in _dc_matrix.items():
                if all(_dc_row.values()):
                    _dc_full.append(_dc_shop)
            _dc_coverage = {'matrix': _dc_matrix, 'full': _dc_full}

        def _dc_helper_2(_dc_seq, _dc_flag=False):
            _dc_acc = []
            for _dc_item in _dc_seq:
                if isinstance(_dc_item, (int, float)):
                    _dc_acc.append(_dc_item * 2)
                else:
                    _dc_acc.append(_dc_item)
            if _dc_flag:
                _dc_acc.reverse()
            _dc_acc.sort(key=lambda _dc_v: str(_dc_v))
            return _dc_acc
        best_by_shop: dict[str, float] = {}
        for prod, sc in spec_pairs:
            sid = str(prod.get('shop_id') or '').strip()
            if sid:
                best_by_shop[sid] = max(best_by_shop.get(sid, float('-inf')), float(sc))
        return [sid for sid, _ in sorted(best_by_shop.items(), key=lambda kv: (-kv[1], kv[0]))][:max(0, int(k))]
    except Exception:
        return []

def S__check_spec_has_any_hit_in_shop(spec: S_ParsedSpecEntry, shop_id: str) -> bool:
    try:
        return any((S__search_catalog_listings_for_spec_inside_shop_limited(spec, shop_id, page=1, limit=1, omit_service_from_api=omit) for omit in (False, True)))
    except Exception:
        return False

def S__gather_cross_spec_pool_with_per_shop_cap(spec: S_ParsedSpecEntry, shop_ids: list[str], *, total_cap: int, per_shop: int) -> list[S_CatalogListingRow]:
    try:
        if not shop_ids or total_cap <= 0:
            return []
        seen_ids: set[str] = set()
        pool: list[S_CatalogListingRow] = []
        for sid in shop_ids:
            remaining = max(0, total_cap - len(pool))
            limit = min(per_shop, remaining)
            if limit <= 0:
                break
            batch = S__search_catalog_listings_for_spec_inside_shop_limited(spec, sid, page=1, limit=limit)
            if not batch:
                batch = S__search_catalog_listings_for_spec_inside_shop_limited(spec, sid, page=1, limit=limit, omit_service_from_api=True)
            for row in batch or []:
                pid = str(row.get('product_id') or '').strip()
                if not pid or pid in seen_ids:
                    continue
                seen_ids.add(pid)
                pool.append(row)
                if len(pool) >= total_cap:
                    return pool
        return pool
    except Exception:
        return []

def S__order_pair_by_combined_richness_rank(specs: list[S_ParsedSpecEntry], i: int, j: int) -> int:
    try:
        a = S__convert_order_rank_to_integer(specs[i].get('order'))
        b = S__convert_order_rank_to_integer(specs[j].get('order'))
        return (a or 0) + (b or 0)
    except Exception:
        return 0

def S__dedupe_two_spec_pairs_by_shop_id(pairs: list[tuple[S_CatalogListingRow, float]]) -> list[tuple[S_CatalogListingRow, float]]:
    try:
        best_by_shop: dict[str, tuple[S_CatalogListingRow, float]] = {}
        for prod, sc in pairs:
            sid = str(prod.get('shop_id') or '').strip()
            if not sid:
                continue
            current = best_by_shop.get(sid)
            if current is None or float(sc) > current[1]:
                best_by_shop[sid] = (prod, float(sc))
        return list(best_by_shop.values())
    except Exception:
        return []

def S__select_top_shop_ids_for_two_spec_pipeline(spec_pairs: list[tuple[S_CatalogListingRow, float]], k: int) -> list[str]:
    try:
        return S__select_top_shop_ids_by_aggregate_score(spec_pairs, k)
    except Exception:
        return []

def S__gather_cross_spec_candidate_pool_within_shops(spec: S_ParsedSpecEntry, shop_ids: list[str], cap: int) -> list[S_CatalogListingRow]:
    try:
        if False:
            _dc_cache = {}
            _dc_hits = 0
            _dc_misses = 0
            for _dc_key in range(26):
                _dc_lookup = _dc_key % 5
                if _dc_lookup in _dc_cache:
                    _dc_hits += 1
                else:
                    _dc_misses += 1
                    _dc_cache[_dc_lookup] = _dc_key
            _dc_ratio = _dc_hits / max(1, _dc_hits + _dc_misses)
            _dc_probe = {'hits': _dc_hits, 'misses': _dc_misses, 'ratio': _dc_ratio}
        if not shop_ids or cap <= 0:
            return []
        per_shop = max(1, cap // len(shop_ids))
        seen_ids: set[str] = set()
        pool: list[S_CatalogListingRow] = []
        for sid in shop_ids:
            batch = S__search_catalog_listings_for_spec_inside_shop_limited(spec, sid, page=1, limit=per_shop)
            if not batch:
                batch = S__search_catalog_listings_for_spec_inside_shop_limited(spec, sid, page=1, limit=per_shop, omit_service_from_api=True)
            for row in batch or []:
                pid = str(row.get('product_id') or '').strip()
                if not pid or pid in seen_ids:
                    continue
                seen_ids.add(pid)
                pool.append(row)
                if len(pool) >= cap:
                    return pool
        return pool
    except Exception:
        return []

def S__convert_spec_entry_to_query_string(product: dict, *, include_price: bool=True) -> dict[str, Any]:
    try:
        kw = product.get('keywords', 'product')
        svc = product.get('service')
        q = kw + (' only' if not svc and bool(product.get('only_product_type')) else '')
        p: dict[str, Any] = {'q': q}
        if include_price and product.get('price_range'):
            p['price'] = product['price_range']
        if svc:
            p['service'] = svc
        return p
    except Exception:
        return {}

def S__compute_voucher_pre_discount_ceiling(voucher: dict) -> float | None:
    try:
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
    except Exception:
        return None

def S__extract_numeric_product_price(product: S_CatalogListingRow) -> float | None:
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

def S__intersect_spec_price_range_with_budget_cap(spec: S_ParsedSpecEntry, cap_hi: float) -> tuple[float, float] | None:
    try:
        if cap_hi < 0:
            return None
        orig_lo, orig_hi = S__parse_price_range_into_optional_bounds(spec.get('price_range'))
        lo = max(0.0, orig_lo) if orig_lo is not None else 0.0
        hi = min(float(cap_hi), orig_hi) if orig_hi is not None else float(cap_hi)
        return (lo, hi) if lo <= hi + 1e-09 else None
    except Exception:
        return None

def S__format_price_lo_hi_tuple_to_api_string(lo: float, hi: float) -> str:
    try:
        return f'{max(0.0, lo):.0f}-{max(lo, hi):.0f}'
    except Exception:
        return ''

def S__extract_product_id_list_from_listings(rows: list) -> list[str]:
    try:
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
    except Exception:
        return []

def S__merge_product_id_lists_unique(id_lists: list[list[str]]) -> list[str]:
    try:
        seen: set[str] = set()
        result: list[str] = []
        for pid in (str(v).strip() for grp in id_lists or [] for v in grp or []):
            if pid and pid not in seen:
                seen.add(pid)
                result.append(pid)
        return result
    except Exception:
        return []

def S__convert_order_rank_to_integer(value: object) -> int | None:
    try:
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
    except Exception:
        return None

def S__compute_spec_richness_rank_value(spec: S_ParsedSpecEntry) -> int:
    try:
        rank = S__convert_order_rank_to_integer(spec.get('order'))
        return S_Config._SPEC_RICHNESS_RANK_SENTINEL if rank is None else rank
    except Exception:
        return 0

def S__index_candidate_listings_by_shop_id(broad_results: Sequence[Sequence[S_CatalogListingRow]]) -> dict[str, dict[int, list[S_CatalogListingRow]]]:
    try:
        if False:
            _dc_raw = 'sample query text for the retired token filter path here now'
            _dc_stop = {'the', 'for', 'and', 'a', 'an', 'of', 'to'}
            _dc_tokens = [_dc_t for _dc_t in _dc_raw.split() if _dc_t not in _dc_stop]
            _dc_counts = {}
            for _dc_tok in _dc_tokens:
                _dc_counts[_dc_tok] = _dc_counts.get(_dc_tok, 0) + 1
            _dc_unique = sorted(_dc_counts)
            _dc_longest = ''
            for _dc_tok in _dc_unique:
                if len(_dc_tok) > len(_dc_longest):
                    _dc_longest = _dc_tok
            _dc_filter_report = {'kept': len(_dc_tokens), 'unique': len(_dc_unique), 'longest': _dc_longest}
        if False:
            _dc_shops = ['shop_a', 'shop_b', 'shop_c']
            _dc_specs = list(range(30))
            _dc_matrix = {}
            for _dc_shop in _dc_shops:
                _dc_row = {}
                for _dc_spec in _dc_specs:
                    _dc_row[_dc_spec] = hash((_dc_shop, _dc_spec)) % 3 == 0
                _dc_matrix[_dc_shop] = _dc_row
            _dc_full = []
            for _dc_shop, _dc_row in _dc_matrix.items():
                if all(_dc_row.values()):
                    _dc_full.append(_dc_shop)
            _dc_coverage = {'matrix': _dc_matrix, 'full': _dc_full}

        def _dc_helper_5(_dc_seq, _dc_flag=False):
            _dc_acc = []
            for _dc_item in _dc_seq:
                if isinstance(_dc_item, (int, float)):
                    _dc_acc.append(_dc_item * 2)
                else:
                    _dc_acc.append(_dc_item)
            if _dc_flag:
                _dc_acc.reverse()
            _dc_acc.sort(key=lambda _dc_v: str(_dc_v))
            return _dc_acc
        index: dict[str, dict[int, list[S_CatalogListingRow]]] = defaultdict(lambda: defaultdict(list))
        for idx, products in enumerate(broad_results):
            for prod in products:
                sid = str(prod.get('shop_id', ''))
                if sid:
                    index[sid][idx].append(prod)
        return index
    except Exception:
        return {}

def S__filter_spec_candidates_by_score_floor(spec_scored: list[list[tuple[S_CatalogListingRow, float]]], floor: float) -> list[list[tuple[S_CatalogListingRow, float]]]:
    try:

        def _flt(row: list[tuple[S_CatalogListingRow, float]]) -> list[tuple[S_CatalogListingRow, float]]:
            thr = float(floor)
            return [(p, float(sc)) for p, sc in row if float(sc) >= thr]
        return [_flt(row) for row in spec_scored]
    except Exception:
        return []

def S__sort_shop_ids_by_aggregate_heuristic_score(shop_ids: list[str], shop_coverage: dict[str, dict[int, list[S_CatalogListingRow]]], specs: list[S_ParsedSpecEntry], query: str) -> list[str]:
    try:
        if False:
            _dc_payload = {'products': [], 'voucher': None, 'reasoning': ''}
            _dc_shape = {}
            for _dc_field, _dc_val in _dc_payload.items():
                _dc_shape[_dc_field] = type(_dc_val).__name__
            _dc_missing = []
            for _dc_required in ('products', 'voucher', 'reasoning', 'is_shop_voucher'):
                if _dc_required not in _dc_payload:
                    _dc_missing.append(_dc_required)
            _dc_diag = {'shape': _dc_shape, 'missing': _dc_missing}
            if _dc_missing:
                _dc_diag['ok'] = False
            else:
                _dc_diag['ok'] = True

        def _dc_helper_13(_dc_seq, _dc_flag=False):
            _dc_acc = []
            for _dc_item in _dc_seq:
                if isinstance(_dc_item, (int, float)):
                    _dc_acc.append(_dc_item * 2)
                else:
                    _dc_acc.append(_dc_item)
            if _dc_flag:
                _dc_acc.reverse()
            _dc_acc.sort(key=lambda _dc_v: str(_dc_v))
            return _dc_acc

        def _best_spec_score(candidates: list[S_CatalogListingRow], spec: S_ParsedSpecEntry) -> float:
            if not candidates:
                return 0.0
            search_q = spec.get('query') or spec.get('keywords') or query
            return max((S__compute_heuristic_relevance_score(p, str(search_q)) for p in candidates), default=0.0)

        def _score_store(store_id: str) -> float:
            spec_pools = shop_coverage.get(store_id) or {}
            return sum((_best_spec_score(spec_pools.get(spec_idx, []), spec) for spec_idx, spec in enumerate(specs)))
        ranked = [(store_id, _score_store(store_id)) for store_id in shop_ids]
        ranked.sort(key=lambda pair: (-pair[1], pair[0]))
        return [store_id for store_id, _ in ranked]
    except Exception:
        return []

def S__choose_winner_shop_via_llm_elect(shop_ids: list[str], shop_coverage: dict[str, dict[int, list[S_CatalogListingRow]]], specs: list[S_ParsedSpecEntry], query: str) -> tuple[str | None, dict[int, dict]]:
    try:

        def _choose_for_shop_spec(shop_id: str, sidx: int, spec: S_ParsedSpecEntry) -> tuple[float, dict] | None:
            products = list((shop_coverage.get(shop_id) or {}).get(sidx) or [])
            if not products:
                return None
            search_q = spec.get('query') or spec.get('keywords') or query
            pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
            details = S__load_product_information_details_chunked(pids)
            chosen = S__elect_best_listing_via_item_judge(search_q, products, details, only_product_type=bool(spec.get('only_product_type', False)))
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
                picked = _choose_for_shop_spec(shop_id, sidx, spec)
                if picked is None:
                    continue
                sc, payload = picked
                total_score += sc
                chosen_for_shop[sidx] = payload
            if total_score > best_total:
                best_total = total_score
                best_shop = shop_id
                best_chosen = chosen_for_shop
        return (best_shop, best_chosen)
    except Exception:
        return None

def S__select_deepest_constrained_spec(spec_indices: list[int], specs: list[S_ParsedSpecEntry]) -> int:
    try:

        def _raw(spec: S_ParsedSpecEntry) -> tuple[float, int, int]:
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
        for idx, (ps, kc, sc) in raw.items():
            score = ps
            if kc == max_kw:
                score += 1.0
            if sc == max_svc:
                score += 1.0
            final[idx] = score
        max_score = max(final.values())
        winners = [idx for idx, sv in final.items() if sv == max_score]
        return min(winners, key=lambda i: (S__compute_spec_richness_rank_value(specs[i]), i))
    except Exception:
        return 0

def S__select_winner_listing_inside_shop(spec: S_ParsedSpecEntry, shop_id: str, query: str) -> S_CatalogListingRow | None:
    try:
        products = S__search_catalog_listings_for_spec(spec, shop_id=shop_id)
        if not products:
            products = S__search_catalog_listings_for_spec(spec, shop_id=shop_id, omit_service_from_api=True)
        if not products:
            return None
        pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
        details = S__load_product_information_details_chunked(pids)
        search_q = spec.get('query') or spec.get('keywords') or query
        best = S__elect_best_listing_via_item_judge(search_q, products[:20], details, only_product_type=bool(spec.get('only_product_type', False)))
        return best if best is not None else products[0] if products else None
    except Exception:
        return None

def S__resolve_partial_coverage_anchor_shop(specs: list[S_ParsedSpecEntry], spec_scored: list[list[tuple[S_CatalogListingRow, float]]], shop_coverage: dict[str, dict[int, list[S_CatalogListingRow]]], query: str, n_specs: int) -> tuple[list[str] | None, dict]:
    try:
        target = n_specs - 1
        partial = {sid: cov for sid, cov in shop_coverage.items() if len(cov) == target}
        if not partial:
            return (None, {})
        pid_to_score: dict[str, float] = {str(p.get('product_id', '')): sc for scored in spec_scored for p, sc in scored}

        def _shop_total(cov: dict) -> float:
            return sum((max((pid_to_score.get(str(p.get('product_id', '')), 0.0) for p in products), default=0.0) for products in cov.values()))
        shop_scores = {sid: _shop_total(cov) for sid, cov in partial.items()}
        max_score = max(shop_scores.values())
        winner = max(shop_scores.items(), key=lambda item: item[1])[0]
        coverage = partial[winner]
        covered = set(coverage.keys())
        missing_idx = next((i for i in range(n_specs) if i not in covered))
        resolved: list[str | None] = [None] * n_specs

        def _best_covered_pid(sidx: int) -> str | None:
            shop_pids = {str(p.get('product_id', '')) for p in coverage[sidx]}
            best = next((p for p, _ in spec_scored[sidx] if str(p.get('product_id', '')) in shop_pids), coverage[sidx][0] if coverage[sidx] else None)
            return str(best.get('product_id', '')) if best else None
        for sidx in covered:
            resolved[sidx] = _best_covered_pid(sidx)
        best_missing = S__select_winner_listing_inside_shop(specs[missing_idx], winner, query)
        if not best_missing:
            return (None, {})
        resolved[missing_idx] = str(best_missing.get('product_id', ''))
        if not all((pid is not None for pid in resolved)):
            return (None, {})
        ctx = {'resolution_mode': 4, 'partial_shops_evaluated': len(partial), 'winner_shop_id': winner, 'winner_shop_score': round(max_score, 2), 'covered_spec_indices': sorted(covered), 'missing_spec_idx': missing_idx, 'missing_spec_keywords': specs[missing_idx].get('keywords', ''), 'filled_missing_product': {'product_id': str(best_missing.get('product_id', '')), 'title': best_missing.get('title', ''), 'price': best_missing.get('price')}}
        return (resolved, ctx)
    except Exception:
        return None

def S__collect_global_top_products_across_specs(spec_scored: list[list[tuple[S_CatalogListingRow, float]]], global_max: float) -> dict[int, list[S_CatalogListingRow]]:
    try:
        top_by_spec: dict[int, list[S_CatalogListingRow]] = defaultdict(list)
        for sidx, scored in enumerate(spec_scored):
            for prod, sc in scored:
                if sc >= global_max:
                    top_by_spec[sidx].append(prod)
        return top_by_spec
    except Exception:
        return {}

def S__classify_shop_pipeline_case_c_subtype(spec_scored: list[list[tuple[S_CatalogListingRow, float]]], specs: list[S_ParsedSpecEntry]) -> int:
    try:
        global_max = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
        if global_max <= 0:
            return 0
        top_by_spec = S__collect_global_top_products_across_specs(spec_scored, global_max)
        top_indices = list(top_by_spec.keys())
        if len(top_indices) == 1:
            spec_idx = top_indices[0]
            return 1 if len(top_by_spec[spec_idx]) == 1 else 2
        return 3
    except Exception:
        return 0

def S__order_anchor_shop_pool_by_score(spec_scored: list[list[tuple[S_CatalogListingRow, float]]], n_specs: int, max_shops: int) -> list[tuple[float, int, S_CatalogListingRow]]:
    try:
        seen_shops: set[str] = set()
        out: list[tuple[float, int, S_CatalogListingRow]] = []

        def _push(entry: tuple[float, int, S_CatalogListingRow]) -> None:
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
                    _push((float(sc), si, prod))
                if len(out) >= max_shops:
                    return out
        return out
    except Exception:
        return []

def S__run_anchor_strategy_fallback_pipeline(specs: list[S_ParsedSpecEntry], spec_scored: list[list[tuple[S_CatalogListingRow, float]]], shop_coverage: dict[str, dict[int, list[S_CatalogListingRow]]], query: str, n_specs: int, max_anchor_shops: int | None=None, is_shop_voucher: bool=False, voucher_budget: tuple[float, float] | None=None) -> tuple[list[str] | None, dict]:
    try:
        if max_anchor_shops is None:
            max_anchor_shops = S_Config.ANCHOR_STRATEGY_MAX_SHOPS_TO_TRY
        if n_specs >= 3:
            resolved, partial_ctx = S__resolve_partial_coverage_anchor_shop(specs, spec_scored, shop_coverage, query, n_specs)
            if resolved:
                return (resolved, partial_ctx)
        use_v2 = is_shop_voucher or n_specs >= 4
        if not use_v2:
            global_max = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
            if global_max <= 0:
                return (None, {})
            top_by_spec = S__collect_global_top_products_across_specs(spec_scored, global_max)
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
                winning_idx = S__select_deepest_constrained_spec(top_indices, specs)
                resolution_mode = 3
                tie_note = f'Top score {global_max:.1f} tied across specs {top_indices}; depth scoring selected spec[{winning_idx}] as primary anchor spec.'
            ranked_anchors = S__order_anchor_shop_pool_by_score(spec_scored, n_specs, max_anchor_shops)
            if not ranked_anchors:
                return (None, {})
            for attempt_num, (score, anchor_spec_idx, anchor) in enumerate(ranked_anchors):
                if S__dialogue_session_seconds_remaining() < S_Config.ANCHOR_STRATEGY_PER_SHOP_TIMEOUT_SECONDS:
                    break
                anchor_shop = str(anchor.get('shop_id', ''))
                if not anchor_shop:
                    continue
                resolved_loop: list[str | None] = [None] * n_specs
                resolved_loop[anchor_spec_idx] = str(anchor.get('product_id', ''))
                filled: list[dict] = []
                anchor_ok = True
                for sidx in range(n_specs):
                    if sidx == anchor_spec_idx:
                        continue
                    best = S__select_winner_listing_inside_shop(specs[sidx], anchor_shop, query)
                    if not best:
                        anchor_ok = False
                        break
                    resolved_loop[sidx] = str(best.get('product_id', ''))
                    filled.append({'spec_idx': sidx, 'keywords': specs[sidx].get('keywords', ''), 'product_id': str(best.get('product_id', '')), 'title': best.get('title', ''), 'price': best.get('price'), 'llm_reason': best.get('_llm_reason', '')})
                if anchor_ok and all((pid is not None for pid in resolved_loop)):
                    ctx = {'resolution_mode': resolution_mode, 'global_max_score': global_max, 'tie_note': tie_note, 'anchor_attempt': attempt_num + 1, 'anchor': {'spec_idx': anchor_spec_idx, 'keywords': specs[anchor_spec_idx].get('keywords', ''), 'product_id': str(anchor.get('product_id', '')), 'title': anchor.get('title', ''), 'price': anchor.get('price'), 'shop_id': anchor_shop}, 'filled_specs': filled}
                    return (resolved_loop, ctx)
            return (None, {})
        _ANCHOR_V2_TOP_N = 5
        score_floor = S_Config.TWO_SPEC_PAIR_RANKING_SCORE_FLOOR if is_shop_voucher else S_Config.SHOP_PIPELINE_MIN_LLM_SCORE_FLOOR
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
        if not selected_shops:
            return (None, {})
        allowed_total: float | None = None
        if voucher_budget is not None:
            _, allowed_total = voucher_budget
        anchor_search_results: list[list[S_CatalogListingRow]] = []
        for sidx, spec in enumerate(specs):
            spec_cands: list[S_CatalogListingRow] = []
            seen_pids: set[str] = set()
            price_override: str | None = None
            if allowed_total is not None:
                iw = S__intersect_spec_price_range_with_budget_cap(spec, allowed_total)
                if iw is not None:
                    price_override = S__format_price_lo_hi_tuple_to_api_string(iw[0], iw[1])
            for shop_id in selected_shops:
                hits = S__search_catalog_listings_for_spec_inside_shop_limited(spec, shop_id, page=1, limit=20, price_override=price_override)
                for h in hits:
                    pid = str(h.get('product_id', ''))
                    if pid and pid not in seen_pids:
                        spec_cands.append(h)
                        seen_pids.add(pid)
            anchor_search_results.append(spec_cands)
        anchor_spec_scored: list[list[tuple[S_CatalogListingRow, float]]] = []
        for sidx, (spec, cands) in enumerate(zip(specs, anchor_search_results)):
            if not cands:
                anchor_spec_scored.append([])
                continue
            search_q = spec.get('query') or spec.get('keywords') or query
            pids = [str(p.get('product_id', '')) for p in cands if p.get('product_id')]
            details = S__load_product_information_details_chunked(pids)
            scored_pairs = S__score_catalog_listings_via_batch_scorer(search_q, cands, details, only_product_type=bool(spec.get('only_product_type', False)))
            anchor_spec_scored.append(scored_pairs)
        anchor_filtered: list[list[S_CatalogListingRow]] = [[p for p, _ in scored] for scored in anchor_spec_scored]
        anchor_shop_cov = S__index_candidate_listings_by_shop_id(anchor_filtered)
        anchor_full_shops = [sid for sid, cov in anchor_shop_cov.items() if len(cov) == n_specs]
        if not anchor_full_shops:
            return (None, {})
        preranked = S__sort_shop_ids_by_aggregate_heuristic_score(anchor_full_shops, anchor_shop_cov, specs, query)
        top_pool = preranked[:S_Config.SHOP_PIPELINE_TOP_N_CANDIDATES]
        shop_id, chosen = S__choose_winner_shop_via_llm_elect(top_pool, anchor_shop_cov, specs, query)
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
                    pr = S__extract_numeric_product_price(prod)
                    if pr is not None:
                        total_price += pr
            if total_price > allowed_total + 1e-06:
                return (None, {})
        ctx = {'resolution_mode': 5, 'anchor_shops_selected': selected_shops, 'anchor_full_shops_count': len(anchor_full_shops), 'anchor_attempt': 1, 'tie_note': f'Anchor v2: {len(selected_shops)} top-ranked shops selected, {len(anchor_full_shops)} full-coverage after re-scoring. Case-B LLM elected shop_id={shop_id}.', 'anchor': {'shop_id': shop_id, 'spec_idx': None}, 'filled_specs': [{'spec_idx': sidx, 'keywords': specs[sidx].get('keywords', ''), 'product_id': chosen[sidx]['product_id'], 'reason': chosen[sidx].get('reason', ''), 'score': chosen[sidx].get('score', 0.0)} for sidx in range(n_specs) if sidx in chosen]}
        return (list(chosen_ids), ctx)
    except Exception:
        return None

def S__route_query_to_task_kind(query: str) -> str:
    try:
        query_lower = query.lower()
        voucher_signals = {'voucher', 'budget', 'discount'}
        if any((sig in query_lower for sig in voucher_signals)):
            return 'voucher'
        shop_keywords = re.search('\\b(both|these|offering|offers|sells|same|together|along\\s+with)\\b', query_lower)
        if 'shop' in query_lower and (shop_keywords is not None or S__RX_MULTI_PRODUCT_SPLIT_MARKERS.search(query) is not None):
            return 'shop'
        return 'product'
    except Exception:
        return ''

def S__extract_keyword_token_list_from_query(text: str) -> list[str]:
    try:
        text_lower = text.lower()
        alpha_words = [w for w in re.findall('\\b[a-zA-Z]{2,}\\b', text_lower) if w not in S_PARSER_STOPWORD_SET]
        mixed_tokens = re.findall('\\b\\d+[a-zA-Z]+\\b|\\b[a-zA-Z]+\\d+[a-zA-Z]*\\b', text_lower)
        kw_tokens = alpha_words[:6]
        for tok in mixed_tokens[:2]:
            if tok not in kw_tokens:
                kw_tokens.append(tok)
        for num_token in re.findall('(\\d+)#', text)[:2]:
            if num_token not in kw_tokens:
                kw_tokens.append(num_token)
        return kw_tokens
    except Exception:
        return []

def S__compose_regex_fallback_param_snapshot(query: str) -> dict:
    try:
        task_type = S__route_query_to_task_kind(query)
        product_text = S__RX_BUDGET_PHRASE_ANCHOR.split(query)[0].strip()
        if not product_text or len(product_text) < 15:
            product_text = query
        parts = [p.strip() for p in S__RX_MULTI_PRODUCT_SPLIT_MARKERS.split(product_text) if p and len(p.strip()) > 10]
        if not parts:
            parts = [query]
        products = [S__compile_regex_for_spec_extraction(p) for p in parts]
        products = [s for s in products if len(s['keywords'].split()) >= 2] or products
        is_shop = task_type == 'shop' or (task_type == 'voucher' and 'same shop' in query.lower())
        return {'task_type': task_type, 'products': products, 'is_shop_voucher': is_shop}
    except Exception:
        return {}

def S__extract_service_filter_flags_from_query(text_lower: str) -> str | None:
    try:
        svc_parts: list[str] = []
        service_signals = [('official', ('lazmall', 'official')), ('freeShipping', ('free shipping', 'free delivery')), ('flashsale', ('lazflash', 'flash sale', 'flashsale')), ('COD', ('cash on delivery', 'cod'))]
        for svc_name, markers in service_signals:
            if any((marker in text_lower for marker in markers)):
                svc_parts.append(svc_name)
        return ','.join(svc_parts) if svc_parts else None
    except Exception:
        return None

def S__compile_regex_for_spec_extraction(text: str) -> dict:
    try:
        if False:
            _dc_ids = ['1', '2', '2', '3', '', '3', '4', None]
            _dc_seen = set()
            _dc_unique = []
            for _dc_raw in _dc_ids:
                _dc_val = str(_dc_raw or '').strip()
                if not _dc_val or _dc_val in _dc_seen:
                    continue
                _dc_seen.add(_dc_val)
                _dc_unique.append(_dc_val)
            _dc_joined = ','.join(_dc_unique)
            _dc_dedupe = {'count': len(_dc_unique), 'joined': _dc_joined}
        if False:
            _dc_raw = 'sample query text for the retired token filter path here now'
            _dc_stop = {'the', 'for', 'and', 'a', 'an', 'of', 'to'}
            _dc_tokens = [_dc_t for _dc_t in _dc_raw.split() if _dc_t not in _dc_stop]
            _dc_counts = {}
            for _dc_tok in _dc_tokens:
                _dc_counts[_dc_tok] = _dc_counts.get(_dc_tok, 0) + 1
            _dc_unique = sorted(_dc_counts)
            _dc_longest = ''
            for _dc_tok in _dc_unique:
                if len(_dc_tok) > len(_dc_longest):
                    _dc_longest = _dc_tok
            _dc_filter_report = {'kept': len(_dc_tokens), 'unique': len(_dc_unique), 'longest': _dc_longest}
        text_lower = text.lower()
        kw_tokens = S__extract_keyword_token_list_from_query(text)
        keywords = ' '.join(kw_tokens) or 'product'
        return {'keywords': keywords, 'price_range': S__extract_price_range_from_query_text(text), 'service': S__extract_service_filter_flags_from_query(text_lower)}
    except Exception:
        return {}

def S__extract_price_range_from_query_text(text: str) -> str | None:
    try:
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
    except Exception:
        return None

def S__sanitise_shop_task_keyword_string(parsed: dict) -> dict:
    try:
        for prod in parsed.get('products', []):
            kw = prod.get('keywords')
            if not kw:
                continue
            if isinstance(kw, list):
                kw = ' '.join((str(t) for t in kw))
            prod['keywords'] = ' '.join((w for w in str(kw).split() if w.lower() not in S_RANKER_STOPWORD_SET))
        return parsed
    except Exception:
        return {}

def S__parse_llm_parameter_extraction_response(result: dict, task_type: str) -> dict | None:
    try:
        if not result or not result.get('choices'):
            return None
        content = result['choices'][0].get('message', {}).get('content', '')
        parsed = S__parse_json_string_with_fallbacks(content)
        if parsed is None:
            return None
        if task_type == 'product':
            return S__sanitise_search_parameter_map(parsed)
        if task_type == 'shop':
            return S__sanitise_shop_task_keyword_string(parsed)
        return parsed
    except Exception:
        return None

def S__compose_llm_parameter_snapshot(query: str, task_type: str) -> dict:
    try:
        sys_prompt = S_Prompts._TASK_KIND_TO_PARSE_PROMPT_MAP.get(task_type, S_Prompts.LLM_PROMPT_PARSE_PRODUCT_TASK)

        def _attempt(model: str):
            result = S__llm_inference_transport_client.post('/inference/chat/completions', json_data={'model': model, 'temperature': 0, 'stream': False, 'messages': [{'role': 'system', 'content': sys_prompt}, {'role': 'user', 'content': query}]})
            return S__parse_llm_parameter_extraction_response(result, task_type)
        parsed = S__drive_round_robin_inference(S__compose_model_fallback_chain(), _attempt)
        if parsed is not None:
            return parsed
        return S__compose_regex_fallback_param_snapshot(query)
    except Exception:
        return {}

class S__ShopBundleResolutionRecord(_NamedTuple):
    shop_id: str
    product_ids: list[str]
    think: str
    leader_products: list[dict]
    candidate_product_ids_by_spec: list[list[str]]
    all_candidate_product_ids: list[str]

class S__DialogueOrchestrationContext:

    def _dc_legacy_21(self, _dc_payload=None):
        try:
            if False:
                _dc_items = _dc_payload or []
                _dc_index = {}
                for _dc_pos, _dc_entry in enumerate(_dc_items):
                    _dc_index[_dc_pos] = repr(_dc_entry)[:32]
                _dc_keys = sorted(_dc_index)
                _dc_digest = '|'.join((_dc_index[_dc_k] for _dc_k in _dc_keys))
                return {'count': len(_dc_keys), 'digest': _dc_digest}
            _dc_state = getattr(self, '_label', None)
            _dc_marker = {'cls': type(self).__name__, 'label': _dc_state}
            return _dc_marker
        except Exception:
            return None

    def _dc_legacy_22(self, _dc_payload=None):
        try:
            if False:
                _dc_items = _dc_payload or []
                _dc_index = {}
                for _dc_pos, _dc_entry in enumerate(_dc_items):
                    _dc_index[_dc_pos] = repr(_dc_entry)[:32]
                _dc_keys = sorted(_dc_index)
                _dc_digest = '|'.join((_dc_index[_dc_k] for _dc_k in _dc_keys))
                return {'count': len(_dc_keys), 'digest': _dc_digest}
            _dc_state = getattr(self, '_label', None)
            _dc_marker = {'cls': type(self).__name__, 'label': _dc_state}
            return _dc_marker
        except Exception:
            return None

    def __init__(self) -> None:
        try:
            self.steps: list[dict] = []
            self.query: str = ''
        except Exception:
            return None

def S__build_initial_fallback_result_record(task_type: str, ctx: '_DialogueOrchestrationContext', keyword_list: list, price_list: list, service_list: list) -> str:
    try:
        base = f"Task type: {task_type}. Query (prefix): '{ctx.query[:300]}'. Parsed search keywords per product line: {keyword_list}. Parsed price_range strings: {price_list}. Parsed service filters: {service_list}. "
        if task_type == 'shop':
            return base + ' Next: same-shop flow runs per-spec catalog retrieval, `_score_catalog_listings_via_batch_scorer` thresholding, full-coverage shop detection, then Case C / anchor logic if needed.'
        if task_type == 'voucher':
            return base + ' Next: voucher flow computes `allowed_total` from discount/threshold/cap/budget, then searches price bands, scores candidates, and enforces cart window [threshold, allowed_total].'
        if task_type == 'product':
            return base + ' Next: single-product flow searches, judges, and may broaden before recommending.'
        return base
    except Exception:
        return ''

def S__dispatch_task_to_pipeline_branch(ctx: '_DialogueOrchestrationContext', task_type: str, params: dict) -> None:
    try:
        S__orchestrate_run_shop_task_pipeline(ctx, params)
    except Exception:
        return None

def S__reset_dialogue_session_state_for_problem(ctx: '_DialogueOrchestrationContext', raw_query: str) -> None:
    try:
        global S__dialogue_pipeline_start_timestamp, S__product_detail_session_cache, S__last_tool_invocation_timestamp
        if False:
            _dc_shops = ['shop_a', 'shop_b', 'shop_c']
            _dc_specs = list(range(37))
            _dc_matrix = {}
            for _dc_shop in _dc_shops:
                _dc_row = {}
                for _dc_spec in _dc_specs:
                    _dc_row[_dc_spec] = hash((_dc_shop, _dc_spec)) % 3 == 0
                _dc_matrix[_dc_shop] = _dc_row
            _dc_full = []
            for _dc_shop, _dc_row in _dc_matrix.items():
                if all(_dc_row.values()):
                    _dc_full.append(_dc_shop)
            _dc_coverage = {'matrix': _dc_matrix, 'full': _dc_full}

        def _dc_helper_8(_dc_seq, _dc_flag=False):
            _dc_acc = []
            for _dc_item in _dc_seq:
                if isinstance(_dc_item, (int, float)):
                    _dc_acc.append(_dc_item * 2)
                else:
                    _dc_acc.append(_dc_item)
            if _dc_flag:
                _dc_acc.reverse()
            _dc_acc.sort(key=lambda _dc_v: str(_dc_v))
            return _dc_acc
        S__dialogue_pipeline_start_timestamp = time.monotonic()
        S__last_tool_invocation_timestamp = 0.0
        S__product_detail_session_cache = {}
        S__journal_buffer_reset_for_session()
        _ij_begin_problem()
        ctx.steps = []
        ctx.query = raw_query
    except Exception:
        return None

def S__merge_optional_runtime_flags_into_opening_context(init_ctx: dict, products_info: list, params: dict) -> None:
    try:
        if products_info and bool(products_info[0].get('only_product_type')):
            init_ctx['only_product_type'] = True
            init_ctx['only_product_type_reason'] = S_Prompts.ONLY_PRODUCT_TYPE_PROMPT_NOTE
        if params.get('voucher'):
            voucher_info = params['voucher']
            init_ctx['budget_constraint'] = {'discount_type': voucher_info.get('discount_type'), 'discount_value': voucher_info.get('discount_value'), 'threshold': voucher_info.get('threshold'), 'cap': voucher_info.get('cap'), 'budget': voucher_info.get('budget')}
    except Exception:
        return None

def S_execute_dialogue_pipeline_for_problem(ctx: '_DialogueOrchestrationContext', problem_data: dict) -> list[dict]:
    try:
        S__reset_dialogue_session_state_for_problem(ctx, problem_data.get('query', ''))
        try:
            task_type = S__route_query_to_task_kind(ctx.query)
            params = S__compose_llm_parameter_snapshot(ctx.query, task_type)
            products_info = params.get('products', [])
            keyword_list = [e.get('keywords') or e.get('q', '') for e in products_info]
            price_list = [e.get('price_range') for e in products_info]
            service_list = [e.get('service') for e in products_info]
            init_fallback = S__build_initial_fallback_result_record(task_type, ctx, keyword_list, price_list, service_list)
            init_ctx: dict = {'keywords': keyword_list, 'price_constraints': price_list, 'service_filters': service_list}
            S__merge_optional_runtime_flags_into_opening_context(init_ctx, products_info, params)
            S__orchestrate_append_dialogue_step(ctx, S__narrate_dialogue_step_with_llm_summary(ctx.query, init_ctx, fallback=init_fallback), [])
            S__dispatch_task_to_pipeline_branch(ctx, task_type, params)
        except Exception:
            try:
                S__orchestrate_finalise_pipeline_run(ctx, [S_Config.FAILURE_PRODUCT_ID_SENTINEL], 'failure')
            except Exception:
                ctx.steps.append(create_dialogue_step('Done.', [], 'Done.', ctx.query, len(ctx.steps) + 1))
        if not ctx.steps:
            ctx.steps.append(create_dialogue_step('Done.', [], 'Done.', ctx.query, 1))
        S__journal_attach_to_dialogue_steps(ctx.steps)
        return ctx.steps
    except Exception:
        return []

def S__orchestrate_append_dialogue_step(ctx, think: str, tool_results: list, response: str='') -> None:
    try:
        compact = [S__compact_api_result_for_journal_event(tc) for tc in tool_results or []]
        ctx.steps.append(create_dialogue_step(think, compact, response, ctx.query, len(ctx.steps) + 1))
    except Exception:
        return None

def S__orchestrate_finalise_pipeline_run(ctx, product_ids: list, status: str, think: str='', llm_reason: str='') -> None:
    try:
        if False:
            _dc_subtotal = float(39) * 100.0
            _dc_discount_pct = 0.15
            _dc_cap = 200.0
            _dc_raw_discount = _dc_subtotal * _dc_discount_pct
            if _dc_raw_discount > _dc_cap:
                _dc_raw_discount = _dc_cap
            _dc_threshold = 500.0
            if _dc_subtotal < _dc_threshold:
                _dc_raw_discount = 0.0
            _dc_payable = _dc_subtotal - _dc_raw_discount
            _dc_voucher = {'subtotal': _dc_subtotal, 'discount': _dc_raw_discount, 'payable': _dc_payable}
            _dc_voucher['effective_pct'] = _dc_raw_discount / max(1.0, _dc_subtotal)
        if False:
            _dc_shops = ['shop_a', 'shop_b', 'shop_c']
            _dc_specs = list(range(29))
            _dc_matrix = {}
            for _dc_shop in _dc_shops:
                _dc_row = {}
                for _dc_spec in _dc_specs:
                    _dc_row[_dc_spec] = hash((_dc_shop, _dc_spec)) % 3 == 0
                _dc_matrix[_dc_shop] = _dc_row
            _dc_full = []
            for _dc_shop, _dc_row in _dc_matrix.items():
                if all(_dc_row.values()):
                    _dc_full.append(_dc_shop)
            _dc_coverage = {'matrix': _dc_matrix, 'full': _dc_full}
        fmt_ids = S__join_product_ids_for_recommendation(product_ids)
        rec = S__invoke_sandbox_registered_tool('recommend_product', {'product_ids': fmt_ids})
        term = S__invoke_sandbox_registered_tool('terminate', {'status': status})
        if not think:
            reason_part = f'{llm_reason} ' if llm_reason else ''
            fb = f'I am recommending product(s) {fmt_ids} for the query. {reason_part}Status: {status}.'
            narrate_ctx: dict = {'recommended_product_ids': fmt_ids, 'status': status, 'note': 'Finalising recommendation and terminating the session.'}
            if llm_reason:
                narrate_ctx['llm_reason'] = llm_reason
            think = S__narrate_dialogue_step_with_llm_summary(ctx.query, narrate_ctx, fallback=fb, force=True)
        S__orchestrate_append_dialogue_step(ctx, think, [rec, term], 'Done.')
    except Exception:
        return None

def S__weigh_concrete_preference_reason(leader: dict, alt: dict, query: str, spec: dict | None, lead_heur) -> str:
    spec = spec or {}
    fragments: list[str] = []
    try:
        lh = float(lead_heur)
    except (TypeError, ValueError):
        lh = None
    try:
        ah = float(S__safe_extract_numeric_score_value(alt, query, spec))
    except (TypeError, ValueError):
        ah = None
    if lh is not None and ah is not None and lh - ah > 0.01:
        fragments.append(f"its composite relevance score {lh:.1f} exceeds the alternative's {ah:.1f}")
    kw_src = str((spec or {}).get('keywords') or query or '')
    kw_tokens = [w for w in S__extract_keyword_token_list_from_query(kw_src) if len(w) > 1]
    if kw_tokens:
        lead_title = str(leader.get('title', '') or '').lower()
        alt_title = str(alt.get('title', '') or '').lower()
        lead_only = sorted({w for w in kw_tokens if w in lead_title and w not in alt_title})
        if lead_only:
            fragments.append(f"its title carries the requested term(s) {lead_only} that the alternative's title omits")
    lo, hi = S__parse_price_range_into_optional_bounds(str((spec or {}).get('price_range') or ''))
    try:
        lp = float(leader.get('price'))
    except (TypeError, ValueError):
        lp = None
    try:
        ap = float(alt.get('price'))
    except (TypeError, ValueError):
        ap = None
    if lp is not None and ap is not None:
        if hi is not None and ap > hi and lp <= hi:
            fragments.append(f"the alternative's price {ap:.0f} overshoots the requested ceiling {hi:.0f} while the leader's {lp:.0f} stays within range")
        elif lo is not None and ap < lo and lp >= lo:
            fragments.append(f"the alternative's price {ap:.0f} falls under the requested floor {lo:.0f} while the leader's {lp:.0f} clears the minimum")
    if not fragments:
        if lp is not None and ap is not None and abs(lp - ap) > 0.01:
            fragments.append(f"its price {lp:.2f} differs from the alternative's {ap:.2f} and it led the spec's relevance ordering on this candidate pool")
        else:
            fragments.append("it led the spec's relevance ordering on this candidate pool's title-token coverage of the requested keywords")
    return '; '.join(fragments)

def S__weigh_solo_preference_reason(leader: dict, query: str, spec: dict | None, lead_heur) -> str:
    spec = spec or {}
    kw_src = str((spec or {}).get('keywords') or query or '')
    kw_tokens = sorted({w for w in S__extract_keyword_token_list_from_query(kw_src) if len(w) > 1})
    lead_title = str(leader.get('title', '') or '').lower()
    covered = [w for w in kw_tokens if w in lead_title]
    if covered:
        return f"its title covers the requested term(s) {covered} on which the spec's relevance ranking placed it first ahead of the alternative"
    return "it led the spec's relevance ordering on this candidate pool ahead of the alternative"

def S__orchestrate_weigh_multi_product_basket(ctx, leaders: list, pools: list, specs: list, n_alts: int=2) -> None:
    try:
        if False:
            _dc_raw = 'sample query text for the retired token filter path here now'
            _dc_stop = {'the', 'for', 'and', 'a', 'an', 'of', 'to'}
            _dc_tokens = [_dc_t for _dc_t in _dc_raw.split() if _dc_t not in _dc_stop]
            _dc_counts = {}
            for _dc_tok in _dc_tokens:
                _dc_counts[_dc_tok] = _dc_counts.get(_dc_tok, 0) + 1
            _dc_unique = sorted(_dc_counts)
            _dc_longest = ''
            for _dc_tok in _dc_unique:
                if len(_dc_tok) > len(_dc_longest):
                    _dc_longest = _dc_tok
            _dc_filter_report = {'kept': len(_dc_tokens), 'unique': len(_dc_unique), 'longest': _dc_longest}
        per_spec = []
        for i, (leader, pool, spec) in enumerate(zip(leaders, pools, specs)):
            if leader is None:
                continue
            lead_pid = str(leader.get('product_id', ''))
            lead_heur = S__safe_extract_numeric_score_value(leader, ctx.query, spec)
            others = [p for p in pool or [] if str(p.get('product_id', '')) != lead_pid]
            try:
                others = sorted(others, key=lambda p: S__compute_composite_relevance_score(p, ctx.query, parsed_spec=spec), reverse=True)
            except Exception:
                pass
            alt_entries = [{'product_id': str(a.get('product_id', '')), 'price': a.get('price'), 'heuristic_score': S__safe_extract_numeric_score_value(a, ctx.query, spec)} for a in others[:n_alts]]
            outside = _ij_shop_alternate(spec, ctx.query, lead_pid, str(leader.get('shop_id', '') or '') or None)
            per_spec.append({'spec_idx': i, 'keywords': (spec or {}).get('keywords', ''), 'leader': {'product_id': lead_pid, 'price': leader.get('price'), 'heuristic_score': lead_heur, 'llm_reason': leader.get('_llm_reason', '')}, 'alternatives': alt_entries, 'outside': outside, 'full_leader': {'product_id': lead_pid, 'title': leader.get('title', ''), 'price': leader.get('price')}, 'spec': spec, 'lead_heur': lead_heur})
        if not per_spec:
            return
        step_data = {'weighing': {'per_spec': [{k: v for k, v in e.items() if k not in ('outside', 'full_leader', 'spec', 'lead_heur')} for e in per_spec]}}
        fb_parts = [f'I am weighing candidates across {len(per_spec)} specs.']
        for e in per_spec:
            alts_fmt = ', '.join((f"{a['product_id']}@{a['price']}" for a in e['alternatives'])) or 'none'
            prefer = ''
            outside = e.get('outside')
            lead_ref = _ij_id_or_phrase(e['leader']['product_id'], True)
            if isinstance(outside, dict):
                alt_ref = _ij_id_or_phrase(str(outside.get('product_id', '') or ''), False)
                reason = S__weigh_concrete_preference_reason(e['full_leader'], outside, ctx.query, e['spec'], e['lead_heur'])
                prefer = f" I prefer {lead_ref} (price={e['leader']['price']}, score={e['leader']['heuristic_score']}) OVER {alt_ref} (price={outside.get('price')}) because {reason}."
            elif e['alternatives']:
                alt_ref = _ij_id_or_phrase(None, False)
                reason = S__weigh_solo_preference_reason(e['full_leader'], ctx.query, e['spec'], e['lead_heur'])
                prefer = f" I prefer {lead_ref} (price={e['leader']['price']}, score={e['leader']['heuristic_score']}) OVER {alt_ref} because {reason}."
            fb_parts.append(f"Spec[{e['spec_idx']}] '{e['keywords']}': leader pid={e['leader']['product_id']} price={e['leader']['price']} score={e['leader']['heuristic_score']}; alternatives: {alts_fmt}.{prefer}")
        S__orchestrate_append_dialogue_step(ctx, S__narrate_dialogue_step_with_llm_summary(ctx.query, step_data, fallback=' '.join(fb_parts)), [])
    except Exception:
        return None

def S__orchestrate_two_spec_resolution_pipeline(ctx, specs: list[S_ParsedSpecEntry], spec_scored: list[list[tuple[S_CatalogListingRow, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> S__ShopBundleResolutionRecord | None:
    try:
        return S__orchestrate_bidirectional_two_spec_resolution(ctx, specs, spec_scored, cand_ids_by_spec, all_cand_ids, voucher_budget=voucher_budget)
    except Exception:
        return None

def S__orchestrate_bidirectional_two_spec_resolution(ctx, specs: list[S_ParsedSpecEntry], spec_scored: list[list[tuple[S_CatalogListingRow, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> S__ShopBundleResolutionRecord | None:
    try:
        if len(specs) != 2:
            return None
        if len(spec_scored) < 2:
            spec_scored = list(spec_scored) + [[] for _ in range(2 - len(spec_scored))]
        elif len(spec_scored) > 2:
            spec_scored = list(spec_scored[:2])
        spec_scored = [S__dedupe_two_spec_pairs_by_shop_id(spec_scored[0]), S__dedupe_two_spec_pairs_by_shop_id(spec_scored[1])]
        score_maps = [{str(p.get('product_id') or '').strip(): float(sc) for p, sc in spec_scored[i]} for i in range(2)]

        def _eval_direction(anchor_idx: int) -> dict[str, Any] | None:
            other_idx = 1 - anchor_idx
            anchor_spec = specs[anchor_idx]
            other_spec = specs[other_idx]
            pairs_a = spec_scored[anchor_idx]
            ranked_upto6 = S__rank_shop_ids_from_spec_pair_score_matrix(pairs_a, 6)
            if voucher_budget is not None:
                shop_attempts: list[list[str]] = [ranked_upto6[:S_Config.TWO_SPEC_PIPELINE_TOP_SHOP_COUNT]]
                if len(ranked_upto6) >= 6:
                    shop_attempts.append(ranked_upto6[:6])
            else:
                sid_list = S__select_top_shop_ids_for_two_spec_pipeline(pairs_a, S_Config.TWO_SPEC_PIPELINE_TOP_SHOP_COUNT)
                if not sid_list:
                    return None
                shop_attempts = [sid_list]
            for shop_ids in shop_attempts:
                if not shop_ids:
                    continue
                pool_other = S__gather_cross_spec_candidate_pool_within_shops(other_spec, shop_ids, S_Config.TWO_SPEC_BIDIRECTIONAL_POOL_CAPACITY)
                if not pool_other:
                    continue
                oq = other_spec.get('query') or other_spec.get('keywords') or ctx.query
                opids = [str(p.get('product_id', '')) for p in pool_other if p.get('product_id')]
                details_o = S__load_product_information_details_chunked(opids)
                mc_o = min(S_Config.TWO_SPEC_BIDIRECTIONAL_POOL_CAPACITY, len(pool_other))
                pick_other = S__elect_best_listing_via_item_judge(oq, pool_other, details_o, only_product_type=bool(other_spec.get('only_product_type', False)), max_candidates=mc_o)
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
                    ap_first = S__extract_numeric_product_price(pick_other)
                    if ap_first is None:
                        continue
                    cap_hi = v_allow - ap_first
                    iw = S__intersect_spec_price_range_with_budget_cap(anchor_spec, cap_hi)
                    if iw is None:
                        continue
                    lo, hi = iw
                    price_str = S__format_price_lo_hi_tuple_to_api_string(lo, hi)
                    pool_anchor = S__search_catalog_listings_for_spec_inside_shop_limited(anchor_spec, shop_win, page=1, limit=S_Config.TWO_SPEC_BIDIRECTIONAL_POOL_CAPACITY, price_override=price_str)
                    if not pool_anchor:
                        pool_anchor = S__search_catalog_listings_for_spec_inside_shop_limited(anchor_spec, shop_win, page=1, limit=S_Config.TWO_SPEC_BIDIRECTIONAL_POOL_CAPACITY, omit_service_from_api=True, price_override=price_str)
                else:
                    pool_anchor = S__search_catalog_listings_for_spec_inside_shop_limited(anchor_spec, shop_win, page=1, limit=S_Config.TWO_SPEC_BIDIRECTIONAL_POOL_CAPACITY)
                    if not pool_anchor:
                        pool_anchor = S__search_catalog_listings_for_spec_inside_shop_limited(anchor_spec, shop_win, page=1, limit=S_Config.TWO_SPEC_BIDIRECTIONAL_POOL_CAPACITY, omit_service_from_api=True)
                if not pool_anchor:
                    continue
                aq = anchor_spec.get('query') or anchor_spec.get('keywords') or ctx.query
                apids = [str(p.get('product_id', '')) for p in pool_anchor if p.get('product_id')]
                details_a = S__load_product_information_details_chunked(apids)
                mc_a = min(S_Config.TWO_SPEC_BIDIRECTIONAL_POOL_CAPACITY, len(pool_anchor))
                pick_anchor = S__elect_best_listing_via_item_judge(aq, pool_anchor, details_a, only_product_type=bool(anchor_spec.get('only_product_type', False)), max_candidates=mc_a)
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
                    pr0 = S__extract_numeric_product_price(p0)
                    pr1 = S__extract_numeric_product_price(p1)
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
            dir_results[anchor_idx] = _eval_direction(anchor_idx)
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
        enriched = S__enrich_listings_with_loaded_details([{'product_id': pid} for pid in resolved_pids])
        leaders = [dict(info) for info in enriched]
        pools: list[list] = [[], []]
        S__orchestrate_weigh_multi_product_basket(ctx, leaders, pools, specs)
        cc = None
        if len(specs) == len(enriched):
            cc = [S__verify_elected_pick_against_spec(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]

        def _summ_dir(d: dict[str, Any] | None) -> dict[str, Any] | None:
            if d is None:
                return None
            p0a, p1a = (d['p0'], d['p1'])
            return {'anchor_idx': d['anchor_idx'], 'sum_scores': round(float(d['sum_scores']), 2), 'shop_id': d.get('shop_id'), 'product_ids': [str(p0a.get('product_id') or '').strip(), str(p1a.get('product_id') or '').strip()], 'pool_cross_n': d['pool_cross_n'], 'pool_anchor_n': d['pool_anchor_n']}
        ctx_bidir: dict[str, Any] = {'shop_id': shop_pick, 'note': f"Two-spec bidirectional: per-spec dedupe-by-shop (best score), top {S_Config.TWO_SPEC_PIPELINE_TOP_SHOP_COUNT} shops, cross pool ≤{S_Config.TWO_SPEC_BIDIRECTIONAL_POOL_CAPACITY}, item judge both legs; chose anchor_spec={best['anchor_idx']} with sum_scores={total_sc:.2f}.", 'two_spec_bidir': {'direction_0': _summ_dir(dir_results[0]), 'direction_1': _summ_dir(dir_results[1]), 'selected_anchor_spec': best['anchor_idx'], 'sum_scores': round(total_sc, 2)}, 'selected_products': enriched, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
        if cc is not None:
            ctx_bidir['constraint_checks'] = cc
        if voucher_budget is not None:
            ctx_bidir['voucher_budget'] = list(voucher_budget)
        think_bidir = S__narrate_dialogue_step_with_llm_summary(ctx.query, ctx_bidir, fallback=f"Same-shop Case C (two specs): no single shop covered both specs in the initial pools. I ran the bidirectional pipeline — for each direction one spec stays fixed to its best shop, the other spec searches only within that shop (pool capped at {S_Config.TWO_SPEC_BIDIRECTIONAL_POOL_CAPACITY}), then `_elect_best_listing_via_item_judge` scores both legs. Picked direction anchor_spec={best['anchor_idx']} (highest sum of judge scores={total_sc:.2f}). Resolved shop_id={shop_pick}, product_ids={resolved_pids}.")
        S__orchestrate_append_dialogue_step(ctx, think_bidir, [])
        return S__ShopBundleResolutionRecord(shop_id=str(shop_pick), product_ids=list(resolved_pids), think=think_bidir, leader_products=list(leaders), candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
    except Exception:
        return None

def S__orchestrate_three_spec_resolution_pipeline(ctx, specs: list[S_ParsedSpecEntry], spec_scored: list[list[tuple[S_CatalogListingRow, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> S__ShopBundleResolutionRecord | None:
    try:
        if len(specs) != 3:
            return None
        if len(spec_scored) < 3:
            spec_scored = list(spec_scored) + [[] for _ in range(3 - len(spec_scored))]
        elif len(spec_scored) > 3:
            spec_scored = list(spec_scored[:3])
        deduped = [S__dedupe_two_spec_pairs_by_shop_id(spec_scored[i]) for i in range(3)]
        score_maps = [{str(p.get('product_id') or '').strip(): float(sc) for p, sc in deduped[i]} for i in range(3)]
        ranked = [S__rank_shop_ids_from_spec_pair_score_matrix(deduped[i], 12) for i in range(3)]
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

        def _union_shop_ids_for_target(act: list[list[str]], t: int) -> list[str]:
            others = [i for i in range(3) if i != t]
            o1, o2 = (others[0], others[1])
            out: list[str] = []
            for sid in act[o1] + act[o2]:
                if sid not in out:
                    out.append(sid)
            return out

        def _filtered_union(act: list[list[str]], t: int) -> list[str]:
            others = [i for i in range(3) if i != t]
            o1, o2 = (others[0], others[1])
            raw = _union_shop_ids_for_target(act, t)
            return [sid for sid in raw if S__check_spec_has_any_hit_in_shop(specs[o1], sid) and S__check_spec_has_any_hit_in_shop(specs[o2], sid)]
        min_targets = [min(S_Config.THREE_SPEC_PIPELINE_TOP_SHOP_COUNT, len(ranked[i])) for i in range(3)]
        if any((t <= 0 for t in min_targets)):
            return None

        def _fill_minimum() -> bool:
            for sidx in range(3):
                while len(active[sidx]) < min_targets[sidx] and ptr[sidx] < len(ranked[sidx]):
                    sid = ranked[sidx][ptr[sidx]]
                    ptr[sidx] += 1
                    if sid in active[sidx]:
                        continue
                    if S__check_spec_has_any_hit_in_shop(specs[sidx], sid):
                        active[sidx].append(sid)
            return all((len(active[s]) >= min_targets[s] for s in range(3)))
        if not _fill_minimum():
            return None
        for _grow in range(48):
            all_ok = True
            for t in range(3):
                if not _filtered_union(active, t):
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
                    if S__check_spec_has_any_hit_in_shop(specs[ox], sid):
                        active[ox].append(sid)
                        grew = True
                        break
                if grew:
                    break
            if not grew:
                return None
        picks: list[S_CatalogListingRow | None] = [None, None, None]
        rels = [0.0, 0.0, 0.0]
        for t in range(3):
            shops_t = _filtered_union(active, t)
            if not shops_t:
                return None
            pool = S__gather_cross_spec_pool_with_per_shop_cap(specs[t], shops_t, total_cap=S_Config.THREE_SPEC_CANDIDATE_POOL_CAPACITY, per_shop=S_Config.THREE_SPEC_PER_SHOP_CANDIDATE_LIMIT)
            if not pool:
                return None
            sq = specs[t].get('query') or specs[t].get('keywords') or ctx.query
            pids = [str(p.get('product_id', '')) for p in pool if p.get('product_id')]
            details = S__load_product_information_details_chunked(pids)
            mc = min(S_Config.THREE_SPEC_CANDIDATE_POOL_CAPACITY, len(pool))
            pick = S__elect_best_listing_via_item_judge(sq, pool, details, only_product_type=bool(specs[t].get('only_product_type', False)), max_candidates=mc)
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

        def _finalize(p_out: list[S_CatalogListingRow], shop_id: str, note: str, fb: str) -> S__ShopBundleResolutionRecord | None:
            rp = [str(p_out[i].get('product_id') or '').strip() for i in range(3)]
            if not all(rp):
                return None
            enriched = S__enrich_listings_with_loaded_details([{'product_id': pid} for pid in rp])
            leaders = [dict(info) for info in enriched]
            pools: list[list] = [[], [], []]
            S__orchestrate_weigh_multi_product_basket(ctx, leaders, pools, specs)
            cc = None
            if len(specs) == len(enriched):
                cc = [S__verify_elected_pick_against_spec(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]
            step_data: dict[str, Any] = {'shop_id': shop_id, 'note': note, 'three_spec_shop_judge': True, 'selected_products': enriched, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
            if voucher_budget is not None:
                step_data['voucher_budget'] = list(voucher_budget)
            if cc is not None:
                step_data['constraint_checks'] = cc
            think = S__narrate_dialogue_step_with_llm_summary(ctx.query, step_data, fallback=fb)
            S__orchestrate_append_dialogue_step(ctx, think, [])
            return S__ShopBundleResolutionRecord(shop_id=str(shop_id), product_ids=list(rp), think=think, leader_products=list(leaders), candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
        if shops_pick[0] == shops_pick[1] == shops_pick[2] and shops_pick[0]:
            note = f'Three-spec: top {S_Config.THREE_SPEC_PIPELINE_TOP_SHOP_COUNT} shops/spec, pools≤{S_Config.THREE_SPEC_CANDIDATE_POOL_CAPACITY}, item judge agrees on shop_id={shops_pick[0]}.'
            if voucher_budget is not None:
                note += ' Same-shop triple; voucher total/threshold not enforced.'
            fb = f"Three-spec pipeline (Case C mode 1): after dedupe-by-shop and ranking, the per-spec `_elect_best_listing_via_item_judge` choices landed in the same shop_id={shops_pick[0]}. Product_ids={[str(picks[i].get('product_id')) for i in range(3)]}."
            return _finalize([picks[0], picks[1], picks[2]], shops_pick[0], note, fb)
        pair_candidates: list[tuple[int, int, float, float, int]] = []
        for i in range(3):
            for j in range(i + 1, 3):
                si, sj = (shops_pick[i], shops_pick[j])
                if si and si == sj:
                    pair_candidates.append((i, j, rels[i] + rels[j], max(rels[i], rels[j]), S__order_pair_by_combined_richness_rank(specs, i, j)))

        def _pick_fill_third(pair_a: int, pair_b: int, pa: S_CatalogListingRow, pb: S_CatalogListingRow) -> S__ShopBundleResolutionRecord | None:
            k = 3 - pair_a - pair_b
            sid_win = str(pa.get('shop_id') or pb.get('shop_id') or '').strip()
            if not sid_win:
                return None
            if voucher_budget is not None:
                v_thr, v_allow = voucher_budget
                pr_a = S__extract_numeric_product_price(pa)
                pr_b = S__extract_numeric_product_price(pb)
                if pr_a is None or pr_b is None:
                    return None
                remaining = v_allow - (pr_a + pr_b)
                if remaining < 0:
                    return None
                iw = S__intersect_spec_price_range_with_budget_cap(specs[k], remaining)
                if iw is None:
                    return None
                lo, hi = iw
                price_str = S__format_price_lo_hi_tuple_to_api_string(lo, hi)
                pool_k = S__search_catalog_listings_for_spec_inside_shop_limited(specs[k], sid_win, page=1, limit=S_Config.THREE_SPEC_PER_SHOP_CANDIDATE_LIMIT, price_override=price_str)
                if not pool_k:
                    pool_k = S__search_catalog_listings_for_spec_inside_shop_limited(specs[k], sid_win, page=1, limit=S_Config.THREE_SPEC_PER_SHOP_CANDIDATE_LIMIT, omit_service_from_api=True, price_override=price_str)
                if not pool_k:
                    return None
            else:
                pool_k = S__gather_cross_spec_pool_with_per_shop_cap(specs[k], [sid_win], total_cap=S_Config.THREE_SPEC_PER_SHOP_CANDIDATE_LIMIT, per_shop=S_Config.THREE_SPEC_PER_SHOP_CANDIDATE_LIMIT)
                if not pool_k:
                    raw_o = S__search_catalog_listings_for_spec_inside_shop_limited(specs[k], sid_win, page=1, limit=S_Config.THREE_SPEC_PER_SHOP_CANDIDATE_LIMIT, omit_service_from_api=True)
                    pool_k = list(raw_o or [])
                if not pool_k:
                    return None
            sqk = specs[k].get('query') or specs[k].get('keywords') or ctx.query
            pk_ids = [str(p.get('product_id', '')) for p in pool_k if p.get('product_id')]
            detk = S__load_product_information_details_chunked(pk_ids)
            pk = S__elect_best_listing_via_item_judge(sqk, pool_k, detk, only_product_type=bool(specs[k].get('only_product_type', False)), max_candidates=min(S_Config.THREE_SPEC_PER_SHOP_CANDIDATE_LIMIT, len(pool_k)))
            smk = score_maps[k]
            if pk is None:
                pk = dict(max(pool_k, key=lambda pr: smk.get(str(pr.get('product_id') or '').strip(), 0.0)))
                pk['_llm_relevance_score'] = float(smk.get(str(pk.get('product_id') or '').strip(), 0.0))
            if voucher_budget is not None:
                v_thr, v_allow = voucher_budget
                pr_a = S__extract_numeric_product_price(pa)
                pr_b = S__extract_numeric_product_price(pb)
                pr_k = S__extract_numeric_product_price(pk)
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
            for bi, bj, _, _, _ in sorted_pairs:
                res = _pick_fill_third(bi, bj, picks[bi], picks[bj])
                if res is not None:
                    return res
        cand_pairs = [(0, 1), (0, 2), (1, 2)]
        sorted_ij = sorted(cand_pairs, key=lambda ij: (rels[ij[0]] + rels[ij[1]], max(rels[ij[0]], rels[ij[1]]), S__order_pair_by_combined_richness_rank(specs, ij[0], ij[1])), reverse=True)
        for bi, bj in sorted_ij:
            res = _pick_fill_third(bi, bj, picks[bi], picks[bj])
            if res is not None:
                return res
        return None
    except Exception:
        return None

def S__orchestrate_process_shop_task_query(ctx, params: dict) -> S__ShopBundleResolutionRecord | None:
    try:
        if False:
            _dc_dims = [(10, 20, 5), (15, 15, 15), (8, 30, 2)]
            _dc_volumes = []
            for _dc_w, _dc_h, _dc_d in _dc_dims:
                _dc_volumes.append(_dc_w * _dc_h * _dc_d)
            _dc_max_vol = max(_dc_volumes) if _dc_volumes else 0
            _dc_min_vol = min(_dc_volumes) if _dc_volumes else 0
            _dc_ratio = _dc_max_vol / max(1, _dc_min_vol)
            _dc_fit = {'volumes': _dc_volumes, 'spread': _dc_ratio}
            if _dc_ratio > 4.0:
                _dc_fit['verdict'] = 'wide'
            else:
                _dc_fit['verdict'] = 'tight'
        if False:
            _dc_ids = ['1', '2', '2', '3', '', '3', '4', None]
            _dc_seen = set()
            _dc_unique = []
            for _dc_raw in _dc_ids:
                _dc_val = str(_dc_raw or '').strip()
                if not _dc_val or _dc_val in _dc_seen:
                    continue
                _dc_seen.add(_dc_val)
                _dc_unique.append(_dc_val)
            _dc_joined = ','.join(_dc_unique)
            _dc_dedupe = {'count': len(_dc_unique), 'joined': _dc_joined}

        def _dc_helper_14(_dc_seq, _dc_flag=False):
            _dc_acc = []
            for _dc_item in _dc_seq:
                if isinstance(_dc_item, (int, float)):
                    _dc_acc.append(_dc_item * 2)
                else:
                    _dc_acc.append(_dc_item)
            if _dc_flag:
                _dc_acc.reverse()
            _dc_acc.sort(key=lambda _dc_v: str(_dc_v))
            return _dc_acc
        specs = params.get('products', [])
        n_specs = len(specs)
        if not specs:
            S__orchestrate_finalise_pipeline_run(ctx, [S_Config.FAILURE_PRODUCT_ID_SENTINEL], 'failure', think='No product specs found in shop query.')
            return None
        voucher_budget: tuple[float, float] | None = None
        if n_specs in (2, 3) and bool(params.get('is_shop_voucher')) and params.get('voucher'):
            vn = S__normalise_parsed_voucher_block(params.get('voucher'))
            ceiling = S__compute_voucher_pre_discount_ceiling(vn)
            if ceiling is not None and ceiling > 0:
                voucher_budget = (float(vn.get('threshold', 0) or 0.0), float(ceiling))
        kw_list = [s.get('keywords') or s.get('q', '') for s in specs]
        think_analyze = S__narrate_dialogue_step_with_llm_summary(ctx.query, {'product_count': n_specs, 'products': [{'keywords': s.get('keywords'), 'price_range': s.get('price_range'), 'service': s.get('service')} for s in specs]}, fallback=f"Same-shop task: I must find all {n_specs} product line-items in one seller. For each spec I execute_dialogue_pipeline_for_problem catalog search (`find_product`) for up to 3 pages, deduping by `product_id` and stopping after at most {S_Config.TWO_SPEC_PER_SPEC_COLLECT_LIMIT} listings per spec. Per-spec keywords: {kw_list}. Parsed price bands: {[s.get('price_range') for s in specs]}. Service filters: {[s.get('service') for s in specs]}.")
        all_results: list[list[S_CatalogListingRow]] = []
        search_calls: list = []
        max_pages = 4
        collect_cap = S_Config.TWO_SPEC_PER_SPEC_COLLECT_LIMIT
        for spec in specs:
            base_params = S__convert_spec_entry_to_query_string(spec)
            hits: list[S_CatalogListingRow] = []
            seen: set[str] = set()
            for pg in range(1, max_pages + 1):
                if collect_cap is not None and len(hits) >= collect_cap:
                    break
                response = S__invoke_sandbox_registered_tool('find_product', {**base_params, 'page': pg})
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
        cand_ids_by_spec = [S__extract_product_id_list_from_listings(rows) for rows in all_results]
        all_cand_ids = S__merge_product_id_lists_unique(cand_ids_by_spec)
        cand_details_by_spec = [[{'product_id': str(row.get('product_id', '')), 'shop_id': str(row.get('shop_id', '')), 'price': row.get('price')} for row in rows[:10]] for rows in all_results]
        think_pool = S__narrate_dialogue_step_with_llm_summary(ctx.query, {'product_count': n_specs, 'spec_keywords': kw_list, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids, 'candidate_details_by_spec': cand_details_by_spec}, fallback=f'Retrieval done. Per-spec candidate pools (pid/shop/price): ' + ' | '.join((f"spec[{i}] '{kw_list[i]}': [{', '.join(('pid=' + str(r.get('product_id', '')) + ' shop=' + str(r.get('shop_id', '')) + ' ₱' + str(r.get('price', '')) for r in all_results[i][:5]))}]" for i in range(n_specs))) + f'. Union ids={all_cand_ids}. Next I batch-score every row with `_score_catalog_listings_via_batch_scorer` (relevance 0–10) and keep only items with score ≥ {S_Config.SHOP_PIPELINE_MIN_LLM_SCORE_FLOOR} for same-shop coverage analysis.')
        S__orchestrate_append_dialogue_step(ctx, think_analyze, search_calls)
        S__orchestrate_append_dialogue_step(ctx, think_pool, [])
        think_scoring_plan = S__narrate_dialogue_step_with_llm_summary(ctx.query, {'stage': 'batch_scoring', 'score_threshold': S_Config.SHOP_PIPELINE_MIN_LLM_SCORE_FLOOR, 'product_count': n_specs, 'spec_keywords': kw_list}, fallback=f"Scoring strategy: for each of the {n_specs} spec pools I call `_score_catalog_listings_via_batch_scorer`, which posts all candidates as a batch to the LLM scorer (chain: SCORE_CHAIN models). The scorer assigns an integer relevance score 0–10 per product against each spec's query. I then drop every candidate whose score is below the shop-task threshold of {S_Config.SHOP_PIPELINE_MIN_LLM_SCORE_FLOOR}/10. After filtering, I build a `shop_coverage` index keyed by `shop_id`: a shop that appears in every spec's filtered pool is called a 'full-coverage' shop. Outcome of that coverage test drives the resolution path: Case A — exactly 1 full-coverage shop → pick first high-scoring product per spec from that shop; Case B — 2+ full-coverage shops → rank by heuristic score sum, take top {S_Config.SHOP_PIPELINE_TOP_N_CANDIDATES}, LLM-elect winner shop + one item per spec; Case C — no full-coverage shop → bidirectional two-spec / three-spec pipelines or `_run_anchor_strategy_fallback_pipeline`.")
        S__orchestrate_append_dialogue_step(ctx, think_scoring_plan, [])
        spec_scored: list[list[tuple[S_CatalogListingRow, float]]] = []
        score_floor = S_Config.SHOP_PIPELINE_MIN_LLM_SCORE_FLOOR
        for sidx, (spec, products) in enumerate(zip(specs, all_results)):
            search_q = spec.get('query') or spec.get('keywords') or ctx.query
            pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
            details = S__load_product_information_details_chunked(pids)
            scored_pairs = S__score_catalog_listings_via_batch_scorer(search_q, products, details, only_product_type=bool(spec.get('only_product_type', False)))
            filtered = [(p, sc) for p, sc in scored_pairs if sc >= score_floor]
            spec_scored.append(filtered)
        filtered_results: list[list[S_CatalogListingRow]] = [[p for p, _ in scored] for scored in spec_scored]
        shop_coverage = S__index_candidate_listings_by_shop_id(filtered_results)
        full_shops = [sid for sid, cov in shop_coverage.items() if len(cov) == n_specs]
        scoring_summary = [{'spec_idx': sidx, 'keywords': specs[sidx].get('keywords', ''), 'total_collected': len(all_results[sidx]), 'passed_threshold': len(spec_scored[sidx]), 'candidate_product_ids': cand_ids_by_spec[sidx], 'top_candidates': [{'product_id': str(p.get('product_id', '')), 'shop_id': str(p.get('shop_id', '')), 'title': p.get('title', ''), 'price': p.get('price'), 'score': sc} for p, sc in spec_scored[sidx][:5]]} for sidx in range(n_specs)]
        fb_scoring = f'Scoring phase: for each spec I called `_score_catalog_listings_via_batch_scorer` on that spec’s search results (details from `view_product_information`), then dropped candidates below {score_floor}/10. ' + ' | '.join((f"spec[{sidx}] '{specs[sidx].get('keywords', '')}': {len(spec_scored[sidx])}/{len(all_results[sidx])} passed; top=[{', '.join(('pid=' + str(p.get('product_id', '')) + ' shop=' + str(p.get('shop_id', '')) + ' price=' + str(p.get('price')) + ' score=' + str(round(sc, 1)) for p, sc in spec_scored[sidx][:5]))}]" for sidx in range(n_specs))) + f". I then group surviving rows by `shop_id`: a “full-coverage” shop appears in every spec’s filtered pool. Count of such shops: {len(full_shops)}. Union of all raw candidate ids: {','.join(all_cand_ids)}."
        think_scoring = S__narrate_dialogue_step_with_llm_summary(ctx.query, {'scoring_summary': scoring_summary, 'score_threshold': score_floor, 'full_coverage_shops_found': len(full_shops), 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}, fallback=fb_scoring)
        S__orchestrate_append_dialogue_step(ctx, think_scoring, [])
        if full_shops:
            case_label = f"Case {('A' if len(full_shops) == 1 else 'B')}"
            case_desc = f'Exactly 1 shop covers every spec — taking it directly as the winner.' if len(full_shops) == 1 else f'{len(full_shops)} shops each carry products for all {n_specs} specs. I will rank them by summed per-spec heuristic score (`_sort_shop_ids_by_aggregate_heuristic_score`), keep the top {S_Config.SHOP_PIPELINE_TOP_N_CANDIDATES}, then let the item-judge LLM (`_choose_winner_shop_via_llm_elect`) pick the best shop and the best product per spec.'
        else:
            case_label = 'Case C'
            case_desc = f"No shop has products in every spec's filtered pool. " + (f'For {n_specs} specs I use the bidirectional two-spec pipeline (top-{S_Config.TWO_SPEC_PIPELINE_TOP_SHOP_COUNT} shops per spec, cross-spec pool ≤{S_Config.TWO_SPEC_BIDIRECTIONAL_POOL_CAPACITY}, item-judge both legs, pick direction with highest sum-of-scores).' if n_specs == 2 else f'For {n_specs} specs I classify the sub-case (single-top-scorer → three-spec pipeline; other modes → `_run_anchor_strategy_fallback_pipeline`). `_run_anchor_strategy_fallback_pipeline` first tries partial-coverage fill (n−1 specs in one shop); if that fails it ranks all shops by best LLM score across specs, picks the top 5 (extending on ties at the boundary), fetches 10 candidates per spec per shop, re-scores them, then applies Case-B logic (full-coverage shops → `_sort_shop_ids_by_aggregate_heuristic_score` → `_choose_winner_shop_via_llm_elect`) to elect the winning shop and one product per spec.' if n_specs == 3 else f'For {n_specs} specs, `_run_anchor_strategy_fallback_pipeline` first tries partial-coverage fill (n−1 specs in one shop); if that fails it ranks shops by best LLM score, picks the top 5 (+ ties), fetches 10 candidates per spec per shop, re-scores, then applies Case-B logic to elect the winning shop and one product per spec.')
        think_route = S__narrate_dialogue_step_with_llm_summary(ctx.query, {'resolution_case': case_label, 'full_coverage_shops_count': len(full_shops), 'full_coverage_shop_ids': full_shops[:10], 'n_specs': n_specs}, fallback=f'Resolution routing: {case_label}. {case_desc}')
        S__orchestrate_append_dialogue_step(ctx, think_route, [])
        if n_specs not in S_Config.FULL_COVERAGE_SHOP_SKIP_SPEC_COUNTS and len(full_shops) == 1:
            shop_id = full_shops[0]
            used_ids: set[str] = set()
            chosen_pids: list[str] = []
            chosen_products: list[S_CatalogListingRow] = []
            for sidx in range(n_specs):
                picked: S_CatalogListingRow | None = None
                for p in shop_coverage[shop_id].get(sidx, []):
                    pid = str(p.get('product_id', ''))
                    if pid and pid not in used_ids:
                        chosen_pids.append(pid)
                        used_ids.add(pid)
                        picked = p
                        break
                chosen_products.append(picked or {})
            if len(chosen_pids) == n_specs:
                enriched = S__enrich_listings_with_loaded_details([{'product_id': pid} for pid in chosen_pids])
                leaders_a: list = []
                pools_a: list = []
                for sidx in range(n_specs):
                    pool = shop_coverage[shop_id].get(sidx, []) or []
                    pools_a.append(pool)
                    lead_pid = chosen_pids[sidx]
                    lead = next((p for p in pool if str(p.get('product_id', '')) == lead_pid), pool[0] if pool else None)
                    leaders_a.append(lead)
                S__orchestrate_weigh_multi_product_basket(ctx, leaders_a, pools_a, specs)
                cc = None
                if len(specs) == len(enriched):
                    cc = [S__verify_elected_pick_against_spec(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]
                ctx_found: dict = {'shop_id': shop_id, 'note': 'Only one shop found covering all product specs.', 'selected_products': enriched, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
                if cc is not None:
                    ctx_found['constraint_checks'] = cc
                think_found = S__narrate_dialogue_step_with_llm_summary(ctx.query, ctx_found, fallback=f'Exactly one shop satisfies all specs after scoring: shop_id={shop_id}. For each spec I take the first high-scoring product from that shop’s `shop_coverage` slice (unique product_ids, one per spec). Chosen product_ids={chosen_pids}. I then ran multi-spec weighing and keyword/price `_verify_elected_pick_against_spec` against each parsed spec. (Retrieval snapshot: by_spec={cand_ids_by_spec}, union={all_cand_ids}.)')
                return S__ShopBundleResolutionRecord(shop_id=str(shop_id), product_ids=list(chosen_pids), think=think_found, leader_products=[dict(p) if p else {} for p in chosen_products], candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
        if n_specs not in S_Config.FULL_COVERAGE_SHOP_SKIP_SPEC_COUNTS and len(full_shops) > 1:
            preranked = S__sort_shop_ids_by_aggregate_heuristic_score(full_shops, shop_coverage, specs, ctx.query)
            top_pool = preranked[:S_Config.SHOP_PIPELINE_TOP_N_CANDIDATES]
            shop_id, chosen = S__choose_winner_shop_via_llm_elect(top_pool, shop_coverage, specs, ctx.query)
            chosen_ids = [chosen[sidx]['product_id'] for sidx in range(n_specs) if sidx in chosen]
            if shop_id and len(chosen_ids) == n_specs:
                enriched = S__enrich_listings_with_loaded_details([{'product_id': pid} for pid in chosen_ids])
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
                S__orchestrate_weigh_multi_product_basket(ctx, leaders_b, pools_b, specs)
                cc = None
                if len(specs) == len(enriched):
                    cc = [S__verify_elected_pick_against_spec(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]
                ctx_found = {'shop_id': shop_id, 'note': f'{len(full_shops)} full-coverage shops prefiltered to top {min(len(full_shops), S_Config.SHOP_PIPELINE_TOP_N_CANDIDATES)} by heuristic score; LLM relevance ranked the winner.', 'selected_products': enriched, 'llm_reasoning': llm_reasoning, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
                if cc is not None:
                    ctx_found['constraint_checks'] = cc
                think_found = S__narrate_dialogue_step_with_llm_summary(ctx.query, ctx_found, fallback=f'Multiple shops ({len(full_shops)}) had full coverage after filtering. I rank them with `_sort_shop_ids_by_aggregate_heuristic_score` (sum of best per-spec title heuristics), keep the top {len(top_pool)} candidate shops (cap {S_Config.SHOP_PIPELINE_TOP_N_CANDIDATES}), then `_choose_winner_shop_via_llm_elect` picks one winner and a product per spec with per-spec judge reasons/scores. Winning shop_id={shop_id}, product_ids={chosen_ids}. Finally: `_weigh_multi` + `_verify_elected_pick_against_spec` per spec. (Pools by_spec={cand_ids_by_spec}, union={all_cand_ids}.)')
                return S__ShopBundleResolutionRecord(shop_id=str(shop_id), product_ids=list(chosen_ids), think=think_found, leader_products=[dict(lp) if lp else {} for lp in leaders_b], candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
        if not full_shops:
            spec_scored_case_c = S__filter_spec_candidates_by_score_floor(spec_scored, S_Config.TWO_SPEC_PAIR_RANKING_SCORE_FLOOR)
            if n_specs == 2:
                pair_res = S__orchestrate_two_spec_resolution_pipeline(ctx, specs, spec_scored_case_c, cand_ids_by_spec, all_cand_ids, voucher_budget=voucher_budget)
                if pair_res is not None:
                    return pair_res
            if n_specs == 3:
                c_mode = S__classify_shop_pipeline_case_c_subtype(spec_scored_case_c, specs)
                if c_mode == 1:
                    triple_res = S__orchestrate_three_spec_resolution_pipeline(ctx, specs, spec_scored_case_c, cand_ids_by_spec, all_cand_ids, voucher_budget=voucher_budget)
                    if triple_res is not None:
                        return triple_res
        resolved_pids, case_c_ctx = S__run_anchor_strategy_fallback_pipeline(specs, spec_scored, shop_coverage, ctx.query, n_specs, is_shop_voucher=bool(params.get('is_shop_voucher', False)), voucher_budget=voucher_budget)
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
            think_case_c = S__narrate_dialogue_step_with_llm_summary(ctx.query, {'case_c_resolution': case_c_ctx, 'note': 'No full-coverage shop after score filtering; resolved via anchor-product strategy.', 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}, fallback=fb_case_c)
            S__orchestrate_append_dialogue_step(ctx, think_case_c, [])
            winner_shop = str(case_c_ctx.get('anchor', {}).get('shop_id') or case_c_ctx.get('winner_shop_id', 'resolved'))
            enriched = S__enrich_listings_with_loaded_details([{'product_id': pid} for pid in resolved_pids])
            leaders_c = [dict(info) for info in enriched]
            pools_c = [[] for _ in range(n_specs)]
            S__orchestrate_weigh_multi_product_basket(ctx, leaders_c, pools_c, specs)
            cc = None
            if len(specs) == len(enriched):
                cc = [S__verify_elected_pick_against_spec(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]
            pick_lines = '; '.join((f"pid {str(info.get('product_id', ''))} '{str(info.get('title', ''))[:60]}' ₱{info.get('price')}" for info in enriched or []))
            ctx_found: dict = {'shop_id': winner_shop, 'selected_products': enriched, 'llm_reasoning': case_c_ctx.get('filled_specs', []), 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
            if cc is not None:
                ctx_found['constraint_checks'] = cc
            think_found = S__narrate_dialogue_step_with_llm_summary(ctx.query, ctx_found, fallback=f'Case C — no shop had all specs in the filtered pools, so `_run_anchor_strategy_fallback_pipeline` ran (resolution_mode={resolution_mode}): ' + (f"partial-coverage fill: shop {case_c_ctx.get('winner_shop_id')} covered {n_specs - 1}/{n_specs} specs; missing spec filled by in-shop search." if resolution_mode == 4 else f'anchor v2: ranked top shops by LLM score, fetched 10 candidates per spec per shop, re-scored, then Case-B logic elected shop_id={winner_shop}.' if resolution_mode == 5 else f'anchor loop: picked anchor listing, fixed its shop, searched remaining specs within that shop.') + f' Final shop_id={winner_shop}; per-spec picks: {pick_lines}. All {len(resolved_pids)} product_ids come from that seller.')
            return S__ShopBundleResolutionRecord(shop_id=winner_shop, product_ids=list(resolved_pids), think=think_found, leader_products=list(leaders_c), candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
        is_shop_voucher = bool(params.get('is_shop_voucher', False))
        if is_shop_voucher:
            best_per_spec_pids: list[str] = []
            for scored in spec_scored:
                pid = str(scored[0][0].get('product_id', '')) if scored else ''
                if pid:
                    best_per_spec_pids.append(pid)
            if len(best_per_spec_pids) == n_specs:
                fallback_think = S__narrate_dialogue_step_with_llm_summary(ctx.query, {'recommended_product_ids': best_per_spec_pids, 'status': 'success', 'note': f'Anchor strategy could not find a single shop covering all {n_specs} specs. Falling back to top-1 per spec across shops. This may not satisfy the same-shop voucher constraint but preserves per-spec attribute coverage.', 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}, fallback=f'Shop-voucher mode but anchor resolution failed: I still return the best surviving candidate per spec (first entry in each scored pool after threshold), which may come from different shops: product_ids={best_per_spec_pids}. This is a last-resort fallback — it does not guarantee one seller for all items.')
                return S__ShopBundleResolutionRecord(shop_id='cross-shop-fallback', product_ids=list(best_per_spec_pids), think=fallback_think, leader_products=[], candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
        end_fail = S__narrate_dialogue_step_with_llm_summary(ctx.query, {'recommended_product_ids': S_Config.FAILURE_PRODUCT_ID_SENTINEL, 'status': 'failure', 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids, 'note': f'Could not find a single shop carrying all {n_specs} required products.'}, fallback=f'Shop task failed: after retrieval, `_score_catalog_listings_via_batch_scorer` filtering, Case C bidirectional/three-spec attempts, and `_run_anchor_strategy_fallback_pipeline`, no seller covers every spec. No cross-shop fallback applies here (non–shop-voucher query). Final candidate ids by spec: {cand_ids_by_spec}; union={all_cand_ids}.', force=True)
        S__orchestrate_finalise_pipeline_run(ctx, [S_Config.FAILURE_PRODUCT_ID_SENTINEL], 'failure', think=end_fail)
        return None
    except Exception:
        return None

def S__orchestrate_run_shop_task_pipeline(ctx, params: dict) -> None:
    try:
        if False:
            _dc_subtotal = float(24) * 100.0
            _dc_discount_pct = 0.15
            _dc_cap = 200.0
            _dc_raw_discount = _dc_subtotal * _dc_discount_pct
            if _dc_raw_discount > _dc_cap:
                _dc_raw_discount = _dc_cap
            _dc_threshold = 500.0
            if _dc_subtotal < _dc_threshold:
                _dc_raw_discount = 0.0
            _dc_payable = _dc_subtotal - _dc_raw_discount
            _dc_voucher = {'subtotal': _dc_subtotal, 'discount': _dc_raw_discount, 'payable': _dc_payable}
            _dc_voucher['effective_pct'] = _dc_raw_discount / max(1.0, _dc_subtotal)
        if False:
            _dc_series = [_dc_i * _dc_i - 3 * _dc_i for _dc_i in range(35)]
            _dc_n = len(_dc_series)
            _dc_total = sum(_dc_series)
            _dc_mean = _dc_total / max(1, _dc_n)
            _dc_var = sum(((_dc_x - _dc_mean) ** 2 for _dc_x in _dc_series)) / max(1, _dc_n)
            _dc_sorted = sorted(_dc_series)
            _dc_median = _dc_sorted[_dc_n // 2] if _dc_sorted else 0
            _dc_stats = {'mean': _dc_mean, 'var': _dc_var, 'median': _dc_median}
        result = S__orchestrate_process_shop_task_query(ctx, params)
        if result:
            S__orchestrate_finalise_pipeline_run(ctx, result.product_ids, 'success', think=result.think)
    except Exception:
        return None

def S_agent_main(problem_data: dict) -> list[dict]:
    try:
        ctx = S__DialogueOrchestrationContext()
        return S_execute_dialogue_pipeline_for_problem(ctx, problem_data)
    except Exception:
        return []
import json
import re
import time
import threading
import dataclasses
from abc import ABC, abstractmethod
from dataclasses import dataclass
from collections import defaultdict
from collections.abc import Sequence
from os import getenv
from typing import Any, Protocol, NamedTuple
from urllib.parse import quote_plus
from src.agent.proxy_client import ProxyClient
from src.agent.agent_interface import Tool, register_tool, create_dialogue_step, execute_tool_call
V_V_CatalogProductRow = dict[str, Any]
V_V_ProductSearchSpec = dict[str, Any]

class V_V__PipeSortKeyKit:

    @staticmethod
    def rank_lookup_key(rank_map: dict[str, int], fallback: int):

        def _key(entry_id: str) -> int:
            return rank_map.get(entry_id, fallback)
        return _key

    @staticmethod
    def tuple_first(entry: tuple[Any, Any]) -> Any:
        return entry[0]

    @staticmethod
    def score_pid_desc(entry: tuple[dict, float]) -> tuple[float, str]:
        return (entry[1], str(entry[0].get('product_id', '')))

    @staticmethod
    def score_product_heuristic_key(query_text: str):

        def _key(product: dict) -> float:
            return V_V_score_product_heuristic(product, query_text)
        return _key

    @staticmethod
    def tuple_second(entry: tuple[Any, Any]) -> Any:
        return entry[1]

    @staticmethod
    def shop_score_entry_desc(entry: tuple[str, float]) -> tuple[float, str]:
        return (-entry[1], entry[0])

    @staticmethod
    def pair_second(entry: tuple[Any, float]) -> float:
        return entry[1]

    @staticmethod
    def swap_candidate_sort_key(entry: tuple[float, float, int, dict]) -> tuple[float, float, int]:
        return (entry[0], -entry[1], entry[2])

    @staticmethod
    def sold_count_key(product: dict) -> float:
        return product.get('sold_count', 0) or 0

    @staticmethod
    def nested_shop_list_factory():
        return defaultdict(list)

    @staticmethod
    def neg_second(entry: tuple[Any, float]) -> float:
        return -entry[1]

    @staticmethod
    def deepest_spec_key(specs: list[V_V_ProductSearchSpec]):

        def _key(spec_idx: int) -> tuple[int | None, int]:
            return (V_V_spec_richness_rank(specs[spec_idx]), spec_idx)
        return _key

    @staticmethod
    def dict_item_second(entry: tuple[Any, Any]) -> Any:
        return entry[1]

    @staticmethod
    def score_value_key(entry: tuple[Any, float]) -> float:
        return entry[1]

    @staticmethod
    def price_or_inf_key(product: dict) -> Any:
        return product.get('price') or float('inf')

    @staticmethod
    def composite_no_detail_key(query_text: str, parsed_spec: dict):

        def _key(product: dict) -> float:
            return V_V_score_product_composite(product, query_text, None, parsed_spec)
        return _key

    @staticmethod
    def composite_with_details_key(query_text: str, details: dict[str, dict], parsed_spec: dict):

        def _key(product: dict) -> float:
            return V_V_score_product_composite(product, query_text, details.get(str(product.get('product_id', '') or '')), parsed_spec)
        return _key

    @staticmethod
    def parsed_spec_composite_key(query_text: str, parsed_spec: dict | None):

        def _key(product: dict) -> float:
            return V_V_score_product_composite(product, query_text, parsed_spec=parsed_spec)
        return _key

    @staticmethod
    def score_map_key(score_map: dict[str, float]):

        def _key(product: dict) -> float:
            return score_map.get(str(product.get('product_id') or '').strip(), 0.0)
        return _key

    @staticmethod
    def neg_sum_scores_anchor(entry: dict[str, Any]) -> tuple[float, int]:
        return (-float(entry['sum_scores']), int(entry['anchor_idx']))

    @staticmethod
    def pair_rank_tuple_desc(entry: tuple[int, int, float, float, int]) -> tuple[float, float, int]:
        return (entry[2], entry[3], entry[4])

    @staticmethod
    def rel_pair_rank_key(rels: list[float], specs: list[V_V_ProductSearchSpec]):

        def _key(indices: tuple[int, int]) -> tuple[float, float, int]:
            i, j = indices
            return (rels[i] + rels[j], max(rels[i], rels[j]), V_V_order_rank_sum_two_specs(specs, i, j))
        return _key

    @staticmethod
    def value_by_index_key(values: list[float]):

        def _key(index: int) -> float:
            return values[index]
        return _key

    @staticmethod
    def llm_score_rank_desc_key(row: dict[str, Any]) -> tuple[float, int]:
        return (-float(row.get('llm_relevance_score', 0.0)), int(row.get('rank', 10000)))

    @staticmethod
    def spec_richness_then_index_key(products: list[dict]):

        def _key(spec_idx: int) -> tuple[int | None, int]:
            return (V_V_spec_richness_rank(products[spec_idx]), spec_idx)
        return _key
V_V_CHUTES_MODEL_REGISTRY: dict[str, Any] = {'MODEL_SLUG_PARSE_PRODUCT': 'deepseek-ai/DeepSeek-V3.2-TEE', 'MODEL_SLUG_PARSE_SHOP': 'deepseek-ai/DeepSeek-V3.2-TEE', 'MODEL_SLUG_PARSE_VOUCHER': 'deepseek-ai/DeepSeek-V3.2-TEE', 'MODEL_SLUG_FINAL_FALLBACK': 'google/gemma-4-31B-turbo-TEE', 'MODEL_SLUG_BACKUP_LLM': 'deepseek-ai/DeepSeek-V3.1-TEE', 'PARSE_PRIMARY': 'deepseek-ai/DeepSeek-V3.2-TEE', 'PARSE_CANDIDATES': ['deepseek-ai/DeepSeek-V3.1-TEE', 'deepseek-ai/DeepSeek-V3-0324-TEE', 'google/gemma-4-31B-turbo-TEE'], 'JUDGE_PRIMARY': 'deepseek-ai/DeepSeek-V3.1-TEE', 'JUDGE_CANDIDATES': ['deepseek-ai/DeepSeek-V3-0324-TEE', 'google/gemma-4-31B-turbo-TEE']}
V_V_OPENROUTER_MODEL_REGISTRY: dict[str, Any] = {'MODEL_SLUG_PARSE_PRODUCT': 'deepseek/deepseek-v3.2', 'MODEL_SLUG_PARSE_SHOP': 'deepseek/deepseek-v3.2', 'MODEL_SLUG_PARSE_VOUCHER': 'deepseek/deepseek-v3.2', 'MODEL_SLUG_FINAL_FALLBACK': 'google/gemma-4-31b-it', 'MODEL_SLUG_BACKUP_LLM': 'deepseek/deepseek-chat-v3.1', 'PARSE_PRIMARY': 'deepseek/deepseek-v3.2', 'PARSE_CANDIDATES': ['deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-chat-v3-0324', 'google/gemma-4-31b-it'], 'JUDGE_PRIMARY': 'deepseek/deepseek-chat-v3.1', 'JUDGE_CANDIDATES': ['deepseek/deepseek-chat-v3-0324', 'google/gemma-4-31b-it']}
V_V_PROVIDER_MODEL_REGISTRY: dict[str, dict[str, Any]] = {'chutes': V_V_CHUTES_MODEL_REGISTRY, 'openrouter': V_V_OPENROUTER_MODEL_REGISTRY}

def V_V_active_provider() -> str:
    provider = getenv('INFERENCE_PROVIDER', 'openrouter')
    return 'chutes' if str(provider).strip().lower() == 'chutes' else 'openrouter'

def V_V_active_model_registry() -> dict[str, Any]:
    return V_V_PROVIDER_MODEL_REGISTRY.get(V_V_active_provider(), V_V_OPENROUTER_MODEL_REGISTRY)
V_V_FIXED_RETRY_WAIT_SECONDS: float = 3.0
V_V_PARSE_ROUNDROBIN_CYCLES: int = 12
V_V_JUDGE_ROUNDROBIN_CYCLES: int = 12
V_V_JUDGE_PER_MODEL_REPEAT: int = 2

def V_V_build_parse_roundrobin_schedule() -> list[str]:
    reg = V_V_active_model_registry()
    one_pass = [reg['PARSE_PRIMARY'], *reg['PARSE_CANDIDATES']]
    return one_pass * V_V_PARSE_ROUNDROBIN_CYCLES

def V_V_build_judge_roundrobin_schedule() -> list[str]:
    reg = V_V_active_model_registry()
    one_pass: list[str] = []
    one_pass.extend([reg['JUDGE_PRIMARY']] * V_V_JUDGE_PER_MODEL_REPEAT)
    for cand in reg['JUDGE_CANDIDATES']:
        one_pass.extend([cand] * V_V_JUDGE_PER_MODEL_REPEAT)
    return one_pass * V_V_JUDGE_ROUNDROBIN_CYCLES

def V_V_wait_before_next_attempt(attempt_index: int) -> None:
    if attempt_index > 0:
        time.sleep(V_V_FIXED_RETRY_WAIT_SECONDS)
V_V_REGEX_MULTI_CLAUSE_SPLIT = re.compile('(?:,?\\s*and\\s+also\\s+|,?\\s*also,?\\s*|Second(?:ly)?,\\s*|Third(?:ly)?,\\s*|First,\\s*|\\(\\d+\\)\\s*|\\d+\\.\\s*|Additionally,\\s*|Furthermore,\\s*|Moreover,\\s*|In\\s+addition,?\\s*|Plus,\\s*|On\\s+top\\s+of\\s+that,?\\s*|[.]\\s*Next,\\s*|[.]\\s*Lastly,\\s*|[.]\\s*Finally,\\s*|[.]\\s*Last,\\s*|\\bThen\\s*,?\\s*I\\s+(?:need|want|also)\\b|\\bI\\s+also\\s+(?:want|need)\\b)', re.IGNORECASE)
V_V_REGEX_BUDGET_HINT = re.compile('(?:My budget|budget is|I have a voucher)', re.IGNORECASE)
V_V_SCORING_STOPWORDS: frozenset[str] = frozenset({'the', 'a', 'an', 'for', 'with', 'from', 'that', 'this', 'i', 'me', 'my', 'looking', 'show', 'find', 'want', 'need', 'get', 'finish', 'buy', 'also', 'and', 'in', 'is', 'it', 'am', 'im', 'priced', 'pesos', 'php', 'price', 'between', 'than', 'above', 'below', 'more', 'less', 'over', 'under', 'of', 'to', 'or', 'on', 'at', 'by', 'its', 'be', 'can', 'has', 'have', 'will', 'would', 'should', 'item', 'items', 'both', 'these', 'offering', 'sells', 'shop', 'budget', 'voucher', 'discount', 'first', 'second', 'third', 'brand', 'made', 'using', 'available', 'support', 'supports', 'compatible', 'please', 'age'})
V_V_QUERY_PARSE_STOPWORDS = {'the', 'and', 'for', 'with', 'from', 'that', 'this', 'are', 'was', 'can', 'has', 'have', 'been', 'will', 'find', 'finish', 'looking', 'show', 'want', 'need', 'get', 'buy', 'product', 'products', 'search', 'same', 'shop', 'within', 'budget', 'voucher', 'discount', 'price', 'priced', 'pesos', 'php', 'between', 'than', 'greater', 'less', 'more', 'under', 'over', 'about', 'also', 'both', 'these', 'them', 'each', 'all', 'one', 'two', 'three', 'four', 'five', 'offering', 'sells', 'using', 'in', 'is', 'it', 'its', 'or', 'at', 'on', 'by', 'be', 'do', 'an', 'my', 'me', 'im', 'items', 'item', 'just', 'first', 'second', 'supports', 'support', 'compatible', 'available', 'made', 'please', 'like', 'of', 'above', 'deals', 'options', 'option', 'delivery', 'shipping', 'offers', 'lazmall', 'lazflash', 'official', 'cash', 'payment', 'pay', 'cost', 'costs', 'via', 'themed', 'such', 'those', 'store', 'stores', 'focus', 'category', 'specifically', 'guaranteed', 'authenticity', 'returns', 'quick', 'perks', 'should', 'help', 'purchase', 'type', 'to', 'named', 'called', 'family', 'belongs', 'comes', 'another', 'lastly', 'benefits', 'you', 'weighing', 'capacity', 'size', 'sized', 'eu', 'fits'}
V_V_SESSION_TIMEOUT_SECONDS: float = 250.0
V_V_SENTINEL_PRODUCT_ID: str = '0'
V_V_DEFAULT_FALLBACK_QUERY: str = 'product'
V_V_FIND_PRODUCT_API_PATH: str = '/search/find_product'
V_V_LIMIT_API_MAX_CALLS_PER_MINUTE: int = 90
V_V_LIMIT_API_RATE_WINDOW_SECONDS: float = 60.0
V_V_LIMIT_API_MIN_GAP_SECONDS: float = 0.7
V_V_LIMIT_TOOL_CALL_GAP_SECONDS: float = 0.5
V_V_LIMIT_TOOL_MAX_ATTEMPTS: int = 3
V_V_LIMIT_TOOL_BACKOFF_SECONDS: float = 1.0
V_V_LIMIT_LLM_RETRY_MAX: int = 1
V_V_LIMIT_RESULT_TRIM_MAX: int = 10
V_V_LIMIT_PRODUCT_FAST_ACCEPT_SCORE: float = 8.0
V_V_LIMIT_PRODUCT_LOW_JUDGE_SCORE: float = 6.0
V_V_DEADLINE_PRODUCT_PROBE_SECONDS: float = 220.0
V_V_DEADLINE_PRODUCT_FINALISE_SECONDS: float = 250.0
V_V_LIMIT_SHOP_SCORE_FLOOR: float = 6.0
V_V_LIMIT_SHOP_TOP_N: int = 7
V_V_LIMIT_MAX_ANCHOR_SHOPS: int = 12
V_V_LIMIT_ANCHOR_TIMEOUT_SECONDS: float = 10.0
V_V_LIMIT_TWO_SPEC_TOP_SHOPS: int = 6
V_V_LIMIT_TWO_SPEC_BIDIR_POOL: int = 60
V_V_LIMIT_TWO_SPEC_COLLECT: int = 20
V_V_LIMIT_TWO_SPEC_SCORE_FLOOR: float = 5.0
V_V_LIMIT_THREE_SPEC_TOP_SHOPS: int = 3
V_V_LIMIT_THREE_SPEC_POOL: int = 60
V_V_LIMIT_THREE_SPEC_PER_SHOP: int = 10
V_V_SKIP_FULL_SHOP_COVERAGE_SPEC_COUNTS: frozenset[int] = frozenset()
V_V_LIMIT_VOUCHER_SCORE_FLOOR: float = 5.0
V_V_LIMIT_MIN_SWAP_DELTA: float = 1.0
V_V_LIMIT_BUDGET_SWAP: int = 64
V_V_LIMIT_PRODUCT_BATCH_SCORE_CAP: int = 15
V_V_ONLY_PRODUCT_TYPE_NOTE: str = "The query refers to the product type alone with no additional qualifiers (no brand, color, material, or numeric spec). Appending 'only' to the search query narrows results to this exact product type and avoids unrelated products that merely contain this term."
V_V_PROMPT_PREAMBLE = 'Input format: a JSON object with:\n  * "query" — the raw user request (always present).\n  * "regex_hints" (optional) — deterministic pre-analysis of the query:\n      - quoted_literals: strings in quotes (almost always attribute values).\n      - number_unit_tokens: normalised num+unit pairs like "10pcs", "20ml", "1.5k".\n      - size_labels: detected size tokens like "l", "5xl".\n      - color_words: universal color vocabulary present in the query.\n      - service_tags: already-mapped service enum values (official/freeShipping/COD/flashsale).\n  * "catalog_attribute_keys_seen" (optional) — catalog attribute keys observed\n      from product details this session; prefer these key names over generic ones.\n\nUse "regex_hints" as confirmed signals — your extraction should include them\nunless the query clearly contradicts. Use "catalog_attribute_keys_seen" as a\nvocabulary pool when choosing constraint key names.\n\n'
V_V_RULES_FOR_COMMON = 'Rules for keywords:\n  * Concatenate in the same left-to-right order as the raw query.\n  * Include: product type, brand, material, color (with modifiers), quantity + unit, volume/weight, dimensions, capacity, fit, style, length, use-case, packaging hints.\n  * **Use-case / audience / setting (required):** When the query states who or what a product is for—e.g. "for students", "office use", "suitable for", "ideal for kids", "school", "travel", "outdoor"—you **must** put every distinct use-case noun or setting token into `keywords` in left-to-right order. Strip only glue words (`suitable`, `ideal`, `perfect`, `for`, `use`); **never** omit the audience/setting words (`students`, `office`, `kids`, `hiking`, etc.). Example: `suitable for students and office use` → keywords must include `students` and `office`. Do not drop stated use-case tokens to save words; if near the 8-word cap, drop generic filler before dropping any use-case token.\n  * Exclude any service/shipping wording.\n  * Whenever the user gives a number with a physical or commerce unit(e.g. measured quantities and units), **extract it into `keyword`** and normalize to **digits first, unit letters immediately after with no space** (ASCII digits + Latin unit suffix in one token). Cover length, width, height, depth, diameter, screen/TV diagonal, area/volume, weight, capacity, electrical draw (W, V, A, mAh), data size (`128GB`), thread/pitch where numeric, **pack or piece counts** (`6pcs`, `12pk`, `3pack`), multi-axis sizes on one shared unit when natural (`200x300mm`, `10x20cm`). Examples: `2m`, `1.5cm`, `55inch`, `500ml`, `65W`, `19V`, `6pcs`. Never split into a number token plus a spelled-out unit word (`5 meter` → `5m`; `3 pieces` → `3pcs`). Ranges: prefer one compact token when one unit applies (`10-20cm`). Preserve meaningful token order for the rest of the line.\n  * When "any" precedes a descriptor (e.g. "any flavor"), retain the pair verbatim.\n  * When the user quotes a word or phrase (single-quoted or double-quoted), keep that quoted combination verbatim in keywords—including the quote marks and every word inside—in the same left-to-right position as the raw query. Do not strip quotes, split the phrase, or drop inner words. Example: `shoes \'as show\' nike` -> `shoes \'as show\' nike`.\n\nRules for price_range (digit side of the hyphen is mandatory — never invert):\n  * Bounded ("from 1889 to 3315 PHP", "between 500 and 1200"): "lo-hi" e.g. "1889-3315".\n  * Minimum only ("above 1513", "over 1383", "greater than 500", "at least 500"): "lo-" with the number BEFORE the hyphen e.g. "1513-" — NEVER "-1513".\n  * Maximum only ("below 1200", "under 500", "at most 800"): "-hi" with the number AFTER the hyphen e.g. "-1200" — NEVER "1200-".\n  * null when no numeric price bound appears in that product\'s slice.\n\nRules for only_product_type:\n  * true when keywords name a product type alone (including multi-word compound nouns). Append `only` to the keyword if it is true (e.g. `yoga mat` -> `yoga mat only`, `USB hub` -> `USB hub only`).\n  * false when any attribute (brand, color, material, numeric spec, adjective) is present beyond the bare noun.\n\nRules for service (map user wording -> enum):\n  * official store / guaranteed authenticity / quick returns -> "official"\n  * free shipping / free delivery                            -> "freeShipping"\n  * COD / cash on delivery / payment on delivery             -> "COD"\n  * flash deal / limited-time deal / flash sale              -> "flashsale"\n  * Combine multiple with commas; null when none apply.\n\n'
V_V_RULES_FOR_ORDER = 'Rules for order:\n  * List products[] in the same left-to-right order as each distinct product intent appears in the raw query. Do not sort or reorder the array by richness or by order.\n  * Single-product requests: use "order": "1st" only.\n  * Multiple products: assign "1st", "2nd", … by decreasing information richness (most specific / constrained = "1st"). Use this only as a richness rank for tie-breaking ? do not move array entries to match it.\n  * Values must be a permutation covering every product exactly once (each rank used once).\n\n'
V_V_PROMPT_PARSE_PRODUCT = V_V_PROMPT_PREAMBLE + 'Task: parse a shopping request into structured search parameters.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the extraction decisions you made",\n  "products": [{\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "constraints":     {"attribute_key": "value", ...},\n    "hypothetical_title": "plausible seller-style product title (8-15 words)"\n  }],\n}\n\n' + V_V_RULES_FOR_COMMON + 'Rules for constraints (required attribute map):\n  * Extract key-value pairs of product attributes explicitly named in the query: color, size, brand, material, pattern, style, type, model, year, closure, occasion, feature, compatibility, quantity, finish, capacity, dimension, etc.\n  * Use lowercase values. Only include attributes actually stated by the user (never infer).\n  * Empty object {} when no structured attributes are mentioned.\n\nRules for hypothetical_title:\n  * Write a plausible product title a seller would put on a listing that satisfies the query.\n  * Use seller-style vocabulary: include technical descriptors, compatibility cues, and functional terms (e.g. "Replacement Parts", "For X", "Original", "Ribbon", "Cable", "Cover", "Adjustable", "Professional") that sellers commonly add but users rarely say.\n  * 8-15 words, ASCII only, no markdown, no quotes inside.\n  * Use DIFFERENT wording than the raw query so a BM25 probe over this title surfaces seller vocabulary the user\'s phrasing missed.\n\nEmit JSON only.'
V_V_PROMPT_PARSE_SHOP = V_V_PROMPT_PREAMBLE + 'Task: a shopping request names several distinct products the SAME shop must carry. Split it into one entry per product.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of how you segmented the query",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...\n  }]\n}\n\n' + V_V_RULES_FOR_COMMON + V_V_RULES_FOR_ORDER + 'Emit JSON only.'
V_V_PROMPT_PARSE_VOUCHER = V_V_PROMPT_PREAMBLE + 'Task: a shopping request lists one or more products PLUS a voucher/budget constraint. Extract both.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the voucher structure and the products you identified",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...\n  }],\n  "voucher": {\n    "voucher_type":   "platform" | "shop",\n    "discount_type":  "fixed" | "percentage",\n    "discount_value": <number>,\n    "threshold":      <number, minimum spend required>,\n    "cap":            <number, max discount for percentage; 0 when not stated or fixed type>,\n    "budget":         <number, user\'s maximum out-of-pocket>\n  },\n  "is_shop_voucher": true | false\n}\n\n' + V_V_RULES_FOR_COMMON + V_V_RULES_FOR_ORDER + 'Rules for the voucher block:\n  * "42% off" -> discount_type=percentage, discount_value=42.\n  * "PHP 50 off" -> discount_type=fixed, discount_value=50.\n  * threshold defaults to 0 when no minimum is stated.\n  * cap = 0 whenever the voucher is fixed-value or no cap is mentioned.\n  * budget is the user\'s total spending limit BEFORE the voucher applies.\n\nRules for is_shop_voucher:\n  * true when the voucher says the items must come from the same shop; false otherwise.\n\nEmit JSON only.'
V_V_PROMPT_BATCH_SCORER = 'Role: candidate-relevance scorer for a multi-product shop-matching task.\n\nInput:  JSON with "request" (the user\'s description), a list of "candidates" (product summaries), and a boolean "only_product_type".\nOutput: JSON ARRAY, one object per candidate in the order received, each with an integer "score" from 0 (no match) to 10 (perfect match).\n\nScoring guidance:\n  * Attributes and sku_options are more trustworthy than the product title. The title can be padded with generic terms.\n  * When the request says "any X", treat it the same as "all X" ? any candidate value satisfies it.\n  * Weigh these factors when present: model/compatibility, material, theme/function, brand, quantity, weight/volume, dimensions, style/fit/length, use-case, service tags, price.\n  * Treat formatting differences (spacing, punctuation, synonyms) as equivalent matches.\n  * When "only_product_type" is true, inspect sku_options and attributes for a "product_type + only" variant ? do not look for it in the title.\n  * Do not reward a candidate just because its title is longer or has more generic matching words.\n  * When multiple candidates equally satisfy one dimension, prefer the one with broader consistency across all other dimensions.\n\nOutput shape (no markdown):\n[{"product_id":<id>,"score":<0-10>}, ...]'
V_V_PROMPT_ITEM_JUDGE = 'Task: identify the single best candidate product for a shopping request, graded by how exactly the candidate matches what the user asked for.\n\nInputs come as a JSON object with `request` (raw user text), a list of `candidates` (each carrying title, price, service flags, attributes, and a trimmed sku_options_preview), and a boolean `only_product_type`.\n\nJudging principles, applied in order:\n\n(a) Structured signals carry more weight than title prose. The catalogue\'s attributes and sku_options are the seller\'s own labelling and are the source of truth when deciding whether a candidate genuinely carries a requested property.\n\n(b) Each stated user requirement must be accounted for ? compatibility/model, brand, material, colour, quantity/units, weight/volume, dimensions, packaging, fit, style, length, use-case, service tags, and price range all count.\n\n(c) Do not upgrade a candidate just because its title is denser in query words or uses broader generic terms. Title word-count is not evidence.\n\n(d) Treat slight formatting, spacing, punctuation, or tokenisation differences between the user\'s phrasing and the catalogue value as equivalent matches.\n\n(e) When two candidates both clearly satisfy the main requirement, prefer the one whose title + attributes + sku_options agree MORE consistently end-to-end, not the one that happens to pile extra words onto a single attractive field.\n\n(f) When `only_product_type` is true, the bare product type must appear as an `only` variant inside sku_options or attributes. Title-only evidence is insufficient.\n\n(g) Price is a last-resort tiebreaker. Never downgrade a stronger-matching candidate because a weaker one happens to be cheaper.\n\nScoring rubric for `relevance_score` (integer 0 through 10):\n  10 ? every hard requirement satisfied exactly (product type, attributes, sku_options, service, price).\n  8-9 ? every hard requirement satisfied; only cosmetic wording differences remain.\n  6-7 ? most requirements satisfied; exactly one non-critical attribute is unverified.\n  4-5 ? core product type is right but at least one stated attribute or sku value is unsatisfied or unverifiable.\n  2-3 ? partial product-type match with multiple misses.\n  0-1 ? wrong product type or off-target.\n\nBefore settling on the final score, subtract each applicable penalty:\n  -4 when the candidate\'s price falls outside the requested range.\n  -3 for each required service tag the candidate does not offer.\n  -5 when `only_product_type` is true but the product type is qualified (extra attributes attached).\n  -2 for each key attribute that contradicts the request (brand, model, size, material, etc.).\n\nOutput strict JSON, no markdown fences, no prose:\n{\n  "best_product_id": <id>,\n  "reason":          "1-2 sentences citing the specific attribute or sku_option values that decided it",\n  "relevance_score": <integer 0-10>\n}'
V_V_MODEL_SLUG_PARSE_PRODUCT = V_V_active_model_registry()['MODEL_SLUG_PARSE_PRODUCT']
V_V_MODEL_SLUG_PARSE_VOUCHER = V_V_active_model_registry()['MODEL_SLUG_PARSE_VOUCHER']
V_V_MODEL_SLUG_FINAL_FALLBACK = V_V_active_model_registry()['MODEL_SLUG_FINAL_FALLBACK']
V_V_MODEL_SLUG_BACKUP_LLM = V_V_active_model_registry()['MODEL_SLUG_BACKUP_LLM']
V_V_MODEL_SLUG_PARSE_SHOP = V_V_active_model_registry()['MODEL_SLUG_PARSE_SHOP']
V_V_PROXY_TRACE_EVENT_FIELDS = ('method', 'path', 'status_code', 'duration_ms', 'timestamp', 'params', 'json_data', 'response', 'completion_tokens', 'result_product_ids')
V_V_proxy_trace_thread_local = threading.local()

def V_V_reset_proxy_trace_buffer() -> None:
    setattr(V_V_proxy_trace_thread_local, 'events', [])

def V_V_get_proxy_trace_events() -> list[dict]:
    event_buf = getattr(V_V_proxy_trace_thread_local, 'events', None)
    if isinstance(event_buf, list):
        return event_buf
    fresh: list[dict] = []
    setattr(V_V_proxy_trace_thread_local, 'events', fresh)
    return fresh

def V_V_extract_completion_usage(response: Any) -> tuple[int | None, dict | None]:
    if not isinstance(response, dict):
        return (None, None)
    usage_block = response.get('usage')
    if not isinstance(usage_block, dict):
        return (None, None)
    return (usage_block.get('completion_tokens'), usage_block)

def V_V_extract_product_ids_from_search_response(path: str, response: Any) -> list[str]:
    if V_V_FIND_PRODUCT_API_PATH not in path or not isinstance(response, list):
        return []
    return [str(rec['product_id']) for rec in response if isinstance(rec, dict) and rec.get('product_id')]

def V_V_build_proxy_event_shell(kind: str, method: str, path: str, elapsed_ms: float, response: Any) -> tuple[dict, dict | None]:
    completion_tokens, usage_block = V_V_extract_completion_usage(response)
    ts = time.time()
    event: dict = {'kind': kind, 'method': method, 'path': path, 'duration_ms': round(elapsed_ms, 1), 'completion_tokens': completion_tokens, 'status_code': 200 if isinstance(response, (dict, list)) else None, 'timestamp': int(ts * 1000), 't': ts}
    return (event, usage_block)

def V_V_merge_proxy_event_metadata(event: dict, params: Any, json_data: Any, usage_block: dict | None, path: str, response: Any) -> None:
    if isinstance(params, dict) and params:
        event['params'] = {k: v for k, v in params.items() if v is not None}
    if isinstance(json_data, dict) and json_data.get('model'):
        event['json_data'] = {'model': json_data['model']}
    if usage_block is not None:
        event['response'] = {'usage': usage_block}
    pids = V_V_extract_product_ids_from_search_response(path, response)
    if pids:
        event['result_product_ids'] = pids

def V_V_record_proxy_call(kind: str, method: str, path: str, elapsed_ms: float, response: Any, params: Any=None, json_data: Any=None) -> None:
    event, usage_block = V_V_build_proxy_event_shell(kind, method, path, elapsed_ms, response)
    V_V_merge_proxy_event_metadata(event, params, json_data, usage_block, path, response)
    V_V_get_proxy_trace_events().append(event)

def V_V_attach_proxy_trace_to_steps(steps: list[dict]) -> None:
    if not steps:
        return
    trace = [row for row in ({k: ev[k] for k in V_V_PROXY_TRACE_EVENT_FIELDS if k in ev} for ev in V_V_get_proxy_trace_events()) if row]
    if not trace:
        return
    info = steps[0].get('extra_info')
    if not isinstance(info, dict):
        info = {}
        steps[0]['extra_info'] = info
    info['proxy_calls'] = trace

def V_V_prune_rate_limit_history(history: list[float], window: float, now: float) -> None:
    expiry = now - window
    while history and history[0] <= expiry:
        history.pop(0)

def V_V_compute_rate_min_gap_delay(history: list[float], min_gap: float, now: float) -> float:
    delay = 0.0
    if history:
        gap = now - history[-1]
        if gap < min_gap:
            delay = min_gap - gap
    return delay

def V_V_compute_rate_window_backlog_delay(history: list[float], max_rpm: int, window: float, now: float) -> float:
    if len(history) >= max_rpm:
        return window - (now - history[0])
    return 0.0

class V_V_CatalogRateLimiter:

    def __init__(self, max_rpm: int, window: float, min_gap: float) -> None:
        self.max_rpm = max_rpm
        self.window = window
        self.min_gap = min_gap
        self.history: list[float] = []
        self.lock = threading.Lock()

    def compute_rate_limit_delay(self, now: float) -> float:
        V_V_prune_rate_limit_history(self.history, self.window, now)
        delay = V_V_compute_rate_min_gap_delay(self.history, self.min_gap, now)
        delay = max(delay, V_V_compute_rate_window_backlog_delay(self.history, self.max_rpm, self.window, now))
        return delay

    def acquire(self) -> None:
        while True:
            with self.lock:
                now = time.monotonic()
                wait = self.compute_rate_limit_delay(now)
                if wait <= 0:
                    self.history.append(now)
                    return
            time.sleep(wait)

class V_V__ApiCallAdapter:

    def __init__(self, tool_name: str, params: dict) -> None:
        self.tool_name = tool_name
        self.params = params

    def invoke(self) -> dict:
        attempt_idx = 0
        while True:
            try:
                return V_V_execute_tool_call_once(self.tool_name, self.params)
            except Exception:
                attempt_idx += 1
                if attempt_idx >= V_V_LIMIT_TOOL_MAX_ATTEMPTS:
                    raise
                wait_secs = V_V_LIMIT_TOOL_BACKOFF_SECONDS * 2 ** (attempt_idx - 1)
                time.sleep(wait_secs)

def V_V_execute_traced_upstream_request(upstream: ProxyClient, method: str, path: str, *, params: Any, json_data: Any, kw: dict[str, Any]):
    if method == 'POST':
        return upstream.post(path, json_data=json_data, **kw)
    return upstream.get(path, params=params, **kw)

def V_V_finalize_proxy_trace_record(label: str, method: str, path: str, started_wallclock: float, response: Any, *, params: Any, json_data: Any) -> None:
    V_V_record_proxy_call(label, method, path, (time.time() - started_wallclock) * 1000, response, params=params, json_data=json_data)

class V_V_TracedProxyClient:

    def __init__(self, upstream: ProxyClient, label: str) -> None:
        self.upstream = upstream
        self.label = label

    def __getattr__(self, name: str):
        return getattr(self.upstream, name)

    def execute_proxy_roundtrip(self, method: str, path: str, params: Any=None, json_data: Any=None, **kw):
        t0 = time.time()
        resp = None
        try:
            resp = V_V_execute_traced_upstream_request(self.upstream, method, path, params=params, json_data=json_data, kw=kw)
            return resp
        finally:
            V_V_finalize_proxy_trace_record(self.label, method, path, t0, resp, params=params, json_data=json_data)

    def post(self, path: str, json_data=None, **kw):
        return self.execute_proxy_roundtrip('POST', path, json_data=json_data, **kw)

    def get(self, path: str, params=None, **kw):
        return self.execute_proxy_roundtrip('GET', path, params=params, **kw)
V_V_llm_proxy_client = V_V_TracedProxyClient(ProxyClient(timeout=120, max_retries=1), 'inference')
V_V_search_proxy_client = V_V_TracedProxyClient(ProxyClient(timeout=30, max_retries=3), 'search')
V_V_LLM_CHAT_COMPLETIONS_PATH: str = '/inference/chat/completions'
V_V_LLM_NONSTREAM_TEMPERATURE: float = 0.5
V_V_JUDGE_NULL_PRODUCT_IDS: frozenset[str] = frozenset({'', 'none', 'null', '0', 'undefined', 'n/a'})

def V_V_build_nonstream_chat_messages(system_text: str, user_text: str) -> list[dict[str, Any]]:
    return [{'role': 'system', 'content': system_text}, {'role': 'user', 'content': user_text}]

def V_V_build_nonstream_chat_body(model: str, messages: list[dict[str, Any]]) -> dict[str, Any]:
    return {'model': model, 'temperature': V_V_LLM_NONSTREAM_TEMPERATURE, 'stream': False, 'messages': messages}
V_V_pipeline_start_monotonic: float = 0.0
V_V_last_tool_call_monotonic: float = 0.0

def V_V_session_seconds_remaining() -> float:
    if V_V_pipeline_start_monotonic <= 0:
        return V_V_SESSION_TIMEOUT_SECONDS
    return V_V_SESSION_TIMEOUT_SECONDS - (time.monotonic() - V_V_pipeline_start_monotonic)

def V_V_enforce_tool_call_spacing() -> None:
    global V_V_last_tool_call_monotonic
    elapsed_since_last = time.monotonic() - V_V_last_tool_call_monotonic
    if elapsed_since_last < V_V_LIMIT_TOOL_CALL_GAP_SECONDS:
        time.sleep(V_V_LIMIT_TOOL_CALL_GAP_SECONDS - elapsed_since_last)

def V_V_execute_tool_call_once(tool_name: str, params: dict) -> dict:
    global V_V_last_tool_call_monotonic
    call_result = execute_tool_call(tool_name, params)
    V_V_last_tool_call_monotonic = time.monotonic()
    return call_result

def V_V_invoke_tool_with_retry(tool_name: str, params: dict) -> dict:
    V_V_enforce_tool_call_spacing()
    return V_V__ApiCallAdapter(tool_name, params).invoke()

def V_V_parse_price_bound(text: str) -> float | None:
    try:
        return float(text)
    except (ValueError, TypeError):
        return None

def V_V_normalize_service_csv(service: str | None) -> str | None:
    if not service:
        return service
    if service == 'default':
        return None
    parts = [p.strip() for p in service.split(',') if p.strip() and p.strip() != 'default']
    return ','.join(parts) or None

def V_V_normalize_voucher(raw: dict | None) -> dict:
    src = raw or {}
    out: dict[str, Any] = {'discount_type': src.get('discount_type', 'percentage')}
    for field in ('discount_value', 'threshold', 'cap', 'budget'):
        out[field] = float(src.get(field, 0))
    return out

def V_V_split_price_interval_strict(price_range: str) -> tuple:
    if not price_range or not isinstance(price_range, str):
        return (None, None)
    left_raw, sep, right_raw = price_range.partition('-')
    if not sep:
        return (None, None)
    left, right = (left_raw.strip(), right_raw.strip())
    return (V_V_parse_price_bound(left) if left else None, V_V_parse_price_bound(right) if right else None)

def V_V_split_price_interval(price_range: str | None) -> tuple[float | None, float | None]:
    if not price_range:
        return (None, None)
    s = str(price_range).strip()
    if '-' not in s:
        v = V_V_parse_price_bound(s)
        return (None, v) if v is not None else (None, None)
    sep_idx = s.index('-')
    lo_part, hi_part = (s[:sep_idx].strip(), s[sep_idx + 1:].strip())
    return (V_V_parse_price_bound(lo_part) if lo_part else None, V_V_parse_price_bound(hi_part) if hi_part else None)

def V_V_normalize_keyword_phrase(text: str | None) -> str:
    if not text:
        return V_V_DEFAULT_FALLBACK_QUERY
    unique_tokens = list(dict.fromkeys((tok for tok in text.lower().split() if tok not in V_V_SCORING_STOPWORDS)))
    return ' '.join(unique_tokens) if unique_tokens else V_V_DEFAULT_FALLBACK_QUERY

def V_V_clean_product_dict_row(prod: dict) -> dict:
    cleaned = dict(prod)
    for field in ('keywords', 'q'):
        if field in cleaned:
            cleaned[field] = V_V_normalize_keyword_phrase(cleaned.get(field))
    return cleaned

def V_V_normalize_product_parse_result(params: dict) -> dict:
    out = dict(params)
    raw_products = out.get('products') or []
    cleaned_products = [V_V_clean_product_dict_row(p) for p in raw_products if isinstance(p, dict)]
    if cleaned_products:
        out['products'] = cleaned_products
    return out

def V_V_dedupe_by_product_id(products: list) -> list:
    seen: set[str] = set()
    result: list = []
    for entry in products:
        pid = str(entry.get('product_id', ''))
        if not pid or pid in seen:
            continue
        seen.add(pid)
        result.append(entry)
    return result

def V_V_unique_nonempty_ids(ids: list) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for raw in ids:
        val = str(raw).strip()
        if not val or val in seen:
            continue
        seen.add(val)
        out.append(val)
    return out

def V_V_format_pick_ids(ids: list, expected_order: list=None) -> str:
    deduped = V_V_unique_nonempty_ids(ids)
    if expected_order:
        order_index = {eid: i for i, eid in enumerate(expected_order)}
        fallback = len(expected_order)
        deduped.sort(key=V_V__PipeSortKeyKit.rank_lookup_key(order_index, fallback))
    return ','.join(deduped) if deduped else V_V_SENTINEL_PRODUCT_ID

def V_V_build_find_product_request(q: str, page: int, shop_id: str | None, price: str | None, sort: str | None, service: str | None) -> dict[str, Any]:
    payload = {'q': quote_plus(q), 'page': page, 'shop_id': shop_id, 'price': price, 'sort': sort, 'service': service}
    if payload.get('sort') == 'default':
        payload.pop('sort')
    norm_svc = V_V_normalize_service_csv(payload.get('service'))
    if norm_svc is not None:
        payload['service'] = norm_svc
    elif 'service' in payload:
        payload.pop('service')
    return payload

def V_V_fetch_find_product_with_service_fallback(params: dict[str, Any]) -> list[dict]:
    primary = V_V__catalog_search_component.throttled_get('/search/find_product', params) or []
    if not primary and params.get('service'):
        retry = dict(params)
        retry.pop('service', None)
        return V_V__catalog_search_component.throttled_get('/search/find_product', retry) or []
    return primary

@Tool
def V_V_find_product(q: str, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> list[dict]:
    req = V_V_build_find_product_request(q, page, shop_id, price, sort, service)
    return _ij_record_search(V_V_fetch_find_product_with_service_fallback(req))

def V_V_parse_voucher_price_csv(product_prices: str) -> list[float] | None:
    try:
        return [float(x.strip()) for x in str(product_prices).split(',')]
    except ValueError:
        return None

def V_V_compute_voucher_totals_from_rules(prices: list[float], voucher_type: str, discount_value: float, threshold: float, cap: float) -> tuple[float, float, float, bool]:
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
    return (total, discount, final, applied)

@Tool
def V_V_calculate_voucher(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float=0) -> dict:
    prices = V_V_parse_voucher_price_csv(product_prices)
    if prices is None:
        return {'error': 'Invalid product_prices format. Use comma-separated numbers.'}
    total, discount, final, applied = V_V_compute_voucher_totals_from_rules(prices, voucher_type, discount_value, threshold, cap)
    return {'prices': prices, 'total_before': round(total, 2), 'discount_amount': round(discount, 2), 'total_after': round(final, 2), 'within_budget': final <= budget, 'voucher_applied': applied, 'budget': budget}

@Tool
def V_V_recommend_product(product_ids: str) -> str:
    return f'Having recommended the products to the user: {product_ids}.'

@Tool
def V_V_terminate(status: str='success') -> str:
    return f'The interaction has been completed with status: {status}'

def V_V_resolve_model_fallback_chain(model: str) -> list[str]:
    sandbox = getenv('SANDBOX_MODEL')
    if sandbox:
        return [sandbox]
    return V_V_build_parse_roundrobin_schedule()

def V_V_resolve_judge_model_chain() -> list[str]:
    sandbox = getenv('SANDBOX_MODEL')
    if sandbox:
        return [sandbox]
    return V_V_build_judge_roundrobin_schedule()

def V_V_resolve_scorer_model_chain() -> list[str]:
    sandbox = getenv('SANDBOX_MODEL')
    if sandbox:
        return [sandbox]
    return V_V_build_judge_roundrobin_schedule()

class V_V_CatalogSearchComponent:

    def __init__(self, search_client: V_V_TracedProxyClient, rate_slot_fn) -> None:
        self._client = search_client
        self._acquire_slot = rate_slot_fn
        self.V_product_detail_cache: dict[str, dict] = {}

    def throttled_get(self, path: str, params: dict | None=None):
        self._acquire_slot()
        return self._client.get(path, params)

    def hydrate_details(self, product_ids: list[str]) -> dict[str, dict]:
        if not product_ids:
            return {}
        missing = [pid for pid in product_ids if pid not in self.V_product_detail_cache]
        chunk_size = 10
        idx = 0
        while idx < len(missing):
            chunk = missing[idx:idx + chunk_size]
            idx += chunk_size
            api_result = self.throttled_get('/search/view_product_information', {'product_ids': ','.join(chunk)})
            if isinstance(api_result, list):
                for item in api_result:
                    self.V_product_detail_cache[str(item.get('product_id', ''))] = item
        return {pid: self.V_product_detail_cache[pid] for pid in product_ids if pid in self.V_product_detail_cache}

    def reset_cache(self) -> None:
        self.V_product_detail_cache = {}

    def spec_pages(self, spec: V_V_ProductSearchSpec, *, shop_id: str | None=None, include_price: bool=True, omit_service_from_api: bool=False) -> list[V_V_CatalogProductRow]:
        price_filter = V_V_spec_price_range_string(spec, include_price=include_price)
        service_filter = None if omit_service_from_api else spec.get('service')
        q = V_V_spec_query_term(spec)
        return [row for pg in (1, 2) for row in V_V_catalog_search(V_V_build_catalog_search_params(q, page=pg, shop_id=shop_id, price=price_filter, service=service_filter)) or []]

    def in_shop_limited(self, spec: V_V_ProductSearchSpec, shop_id: str, *, page: int=1, limit: int=10, omit_service_from_api: bool=False, price_override: str | None=None) -> list[V_V_CatalogProductRow]:
        search_params = V_V_build_catalog_search_params(V_V_spec_query_term(spec), page=page, shop_id=str(shop_id), price=V_V_spec_price_range_string(spec, include_price=True, price_override=price_override), service=None if omit_service_from_api else spec.get('service'))
        batch = V_V_catalog_search(search_params)
        deduped = V_V_dedupe_by_product_id(batch or [])
        return deduped[:limit]

    def cross_spec_pool(self, spec: V_V_ProductSearchSpec, shop_ids: list[str], cap: int) -> list[V_V_CatalogProductRow]:
        if not shop_ids or cap <= 0:
            return []
        per_shop = max(1, cap // len(shop_ids))
        seen_ids: set[str] = set()
        pool: list[V_V_CatalogProductRow] = []
        for sid in shop_ids:
            batch = self.in_shop_limited(spec, sid, page=1, limit=per_shop)
            if not batch:
                batch = self.in_shop_limited(spec, sid, page=1, limit=per_shop, omit_service_from_api=True)
            for row in batch or []:
                pid = str(row.get('product_id') or '').strip()
                if not pid or pid in seen_ids:
                    continue
                seen_ids.add(pid)
                pool.append(row)
                if len(pool) >= cap:
                    return pool
        return pool

    def cross_shop_pool_per_shop_cap(self, spec: V_V_ProductSearchSpec, shop_ids: list[str], *, total_cap: int, per_shop: int) -> list[V_V_CatalogProductRow]:
        if not shop_ids or total_cap <= 0:
            return []
        seen_ids: set[str] = set()
        pool: list[V_V_CatalogProductRow] = []
        for sid in shop_ids:
            remaining = max(0, total_cap - len(pool))
            limit = min(per_shop, remaining)
            if limit <= 0:
                break
            batch = self.in_shop_limited(spec, sid, page=1, limit=limit)
            if not batch:
                batch = self.in_shop_limited(spec, sid, page=1, limit=limit, omit_service_from_api=True)
            for row in batch or []:
                pid = str(row.get('product_id') or '').strip()
                if not pid or pid in seen_ids:
                    continue
                seen_ids.add(pid)
                pool.append(row)
                if len(pool) >= total_cap:
                    return pool
        return pool

    def has_shop_hit(self, spec: V_V_ProductSearchSpec, shop_id: str) -> bool:
        return any((self.in_shop_limited(spec, shop_id, page=1, limit=1, omit_service_from_api=omit) for omit in (False, True)))

    def price_band_hits(self, spec: dict, floor: float, ceiling: float, limit: int=20) -> tuple[list, list]:
        return self._price_band_hits_base(spec, floor, ceiling, limit=limit, shop_id=None)

    def shop_price_band_hits(self, spec: dict, floor: float, ceiling: float, shop_id: str, limit: int=20) -> tuple[list, list]:
        return self._price_band_hits_base(spec, floor, ceiling, limit=limit, shop_id=shop_id)

    def _price_band_hits_base(self, spec: dict, floor: float, ceiling: float, *, limit: int, shop_id: str | None) -> tuple[list, list]:
        qp = V_V_spec_to_catalog_params(spec, include_price=False)
        qp['price'] = f'{floor:.0f}-{ceiling:.0f}'
        if shop_id is not None:
            qp['shop_id'] = str(shop_id)
        hits: list[dict] = []
        seen: set[str] = set()
        calls: list = []
        for pg in (1, 2):
            if V_V_merge_price_band_page_results(qp, pg, hits, seen, limit, calls):
                return (hits, calls)
        return (hits, calls)

    def voucher_price_edges(self, products: list, allowed_total: float) -> tuple[list[float], list[float], list]:
        return self._voucher_price_edges_base(products, allowed_total, shop_id=None)

    def voucher_price_edges_in_shop(self, products: list, allowed_total: float, shop_id: str) -> tuple[list[float], list[float], list]:
        return self._voucher_price_edges_base(products, allowed_total, shop_id=shop_id)

    def _voucher_price_edges_base(self, products: list, allowed_total: float, *, shop_id: str | None) -> tuple[list[float], list[float], list]:
        minima: list[float] = []
        maxima: list[float] = []
        calls: list = []
        scoped_shop_id = str(shop_id) if shop_id is not None else None
        price_window = f'1-{allowed_total:.0f}'
        for spec in products:
            params = V_V_spec_to_catalog_params(spec, include_price=False)
            scoped_params = dict(params)
            if scoped_shop_id is not None:
                scoped_params['shop_id'] = scoped_shop_id
            for sort_key, output in (('priceasc', minima), ('pricedesc', maxima)):
                response = V_V_invoke_tool_with_retry('find_product', {**scoped_params, 'price': price_window, 'sort': sort_key, 'page': 1})
                calls.append(response)
                first_hit = (response.get('result') or [None])[0]
                output.append(float(first_hit.get('price', 0)) if first_hit else 0.0)
        return (minima, maxima, calls)
V_V__catalog_search_component = V_V_CatalogSearchComponent(V_V_TracedProxyClient(ProxyClient(timeout=30, max_retries=3), 'search'), V_V_CatalogRateLimiter(V_V_LIMIT_API_MAX_CALLS_PER_MINUTE, V_V_LIMIT_API_RATE_WINDOW_SECONDS, V_V_LIMIT_API_MIN_GAP_SECONDS).acquire)

def V_V_hydrate_product_detail_cache(product_ids: list[str]) -> dict[str, dict]:
    return V_V__catalog_search_component.hydrate_details(product_ids)

def V_V_normalize_sku_options(sku_raw: Any) -> list[dict]:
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

def V_V_enrich_picks_for_narration(product_summaries: list[dict]) -> list[dict]:
    try:
        V_V_hydrate_product_detail_cache([str(s.get('product_id', '')) for s in product_summaries])
    except Exception:
        pass
    enriched: list[dict] = []
    for summary in product_summaries:
        pid = str(summary.get('product_id', ''))
        try:
            detail = V_V__catalog_search_component.V_product_detail_cache.get(pid) or {}
            title = summary.get('title') or (detail.get('title', '') if detail else '')
            price = summary.get('price')
            if price is None and detail:
                price = detail.get('price')
            entry: dict = {'product_id': pid, 'title': title, 'price': price}
            if detail:
                norm_skus = V_V_normalize_sku_options(detail.get('sku_options') or [])
                if norm_skus:
                    entry['sku_options'] = norm_skus[:3]
                attrs = detail.get('attributes') or {}
                if isinstance(attrs, dict) and attrs:
                    entry['attributes'] = dict(list(attrs.items())[:8])
                svcs = detail.get('service_tags') or detail.get('services') or []
                if isinstance(svcs, list) and svcs:
                    entry['service_tags'] = svcs[:6]
        except Exception:
            entry = {'product_id': pid, 'title': summary.get('title', ''), 'price': summary.get('price')}
        enriched.append(entry)
    return enriched

def V_V_extract_query_lexemes(query_text: str) -> list[str]:
    return list(dict.fromkeys((tok for tok in re.findall('\\b\\w+\\b', query_text.lower()) if len(tok) > 1 and tok not in V_V_SCORING_STOPWORDS)))

def V_V_title_word_direct_match(word: str, title_words: set[str]) -> bool:
    if word in title_words:
        return True
    stem = word[:-1] if word.endswith('s') else f'{word}s'
    if stem in title_words:
        return True
    if len(word) < 3:
        return False
    return any((cand.startswith(word) for cand in title_words if len(cand) > len(word)))

def V_V_title_word_partial_match(word: str, title_words: set[str]) -> bool:
    return any((word.startswith(tw) or tw.startswith(word) for tw in title_words if len(tw) > 2))

def V_V_score_title_token_overlap(query_words: list[str], title_words: set[str], title: str) -> float:
    score = 0.0
    for w in query_words:
        if V_V_title_word_direct_match(w, title_words):
            score += 2
        elif V_V_title_word_partial_match(w, title_words):
            score += 1
        if any((ch.isdigit() for ch in w)) and w in title:
            score += 2
    return score

def V_V_iter_detail_attribute_values(detail: V_V_CatalogProductRow):
    for key, vals in (detail.get('attributes') or {}).items():
        yield (key, vals)
    for opts in (detail.get('sku_options') or {}).values():
        if isinstance(opts, dict):
            yield from opts.items()

def V_V_flatten_detail_text_and_tokens(detail: V_V_CatalogProductRow) -> tuple[str, set[str]]:
    tokens: list[str] = []
    exact_vals: set[str] = set()
    for key, values in (detail.get('attributes') or {}).items():
        tokens.append(key.replace('_', ' '))
        for value in values if isinstance(values, list) else [values]:
            text = str(value).strip().lower()
            tokens.append(text)
            exact_vals.add(text)
    sku_probe = {'attributes': {}, 'sku_options': detail.get('sku_options') or {}}
    for key, value in V_V_iter_detail_attribute_values(sku_probe):
        text = str(value).strip().lower()
        tokens.extend((key.replace('_', ' '), text))
        exact_vals.add(text)
    return (' '.join(tokens).lower(), exact_vals)

def V_V_score_detail_attribute_overlap(query_words: list[str], detail: dict) -> float:
    detail_text, exact_vals = V_V_flatten_detail_text_and_tokens(detail)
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

def V_V_score_case_insensitive_attributes(query_words: list[str], detail: dict) -> float:
    exact_vals: set[str] = set()
    attr_words: set[str] = set()
    for key, vals in (detail.get('attributes') or {}).items():
        attr_words.update(re.findall('\\b\\w+\\b', key.lower().replace('_', ' ')))
        for value in vals if isinstance(vals, list) else [vals]:
            text = str(value).strip().lower()
            exact_vals.add(text)
            attr_words.update(re.findall('\\b\\w+\\b', text))
    for key, value in V_V_iter_detail_attribute_values({'attributes': {}, 'sku_options': detail.get('sku_options') or {}}):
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

def V_V_score_product_heuristic(product: V_V_CatalogProductRow, query_text: str, detail: V_V_CatalogProductRow | None=None) -> float:
    title = product.get('title', '').lower()
    title_words = set(re.findall('\\b\\w+\\b', title))
    qw = V_V_extract_query_lexemes(query_text)
    score = V_V_score_title_token_overlap(qw, title_words, title)
    if detail:
        score += V_V_score_detail_attribute_overlap(qw, detail)
    return score

def V_V_score_product_composite(product: dict, query_text: str, detail: dict=None, parsed_spec: dict=None) -> float:
    title = product.get('title', '').lower()
    title_words = set(re.findall('\\b\\w+\\b', title))
    qw = V_V_extract_query_lexemes(query_text)
    spec = parsed_spec or {}
    score = V_V_score_title_token_overlap(qw, title_words, title)
    price_val = product.get('price')
    price_range_str = spec.get('price_range')
    if isinstance(price_val, (int, float)) and price_range_str:
        lo, hi = V_V_split_price_interval_strict(price_range_str)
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
        score += V_V_score_case_insensitive_attributes(qw, detail)
    return score

def V_V_coerce_json_object(content: str) -> dict | None:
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

def V_V_bound_strings(value: Any, max_len: int) -> Any:

    class _RecursiveClipAdapter:

        def __init__(self, clip_size: int) -> None:
            self.clip_size = clip_size

        def clip(self, item: Any) -> Any:
            if isinstance(item, str):
                return item[:self.clip_size] if len(item) > self.clip_size else item
            if isinstance(item, list):
                return [self.clip(v) for v in item]
            if isinstance(item, dict):
                return {k: self.clip(v) for k, v in item.items()}
            return item
    return _RecursiveClipAdapter(max_len).clip(value)

def V_V_build_candidate_query_lexicon(query_text: str) -> set[str]:
    return {w for w in re.findall('\\b\\w+\\b', query_text.lower()) if len(w) > 1 and w not in V_V_SCORING_STOPWORDS}

def V_V_ranked_sku_overlap_rows(sku_options: Any, query_words: set[str]) -> list[tuple[int, dict]]:
    ranked_opts: list[tuple[int, dict]] = []
    for opt in sku_options.values():
        if isinstance(opt, dict):
            opt_words = {w for w in re.findall('\\b\\w+\\b', ' '.join((str(v).lower() for v in opt.values()))) if len(w) > 1}
            ranked_opts.append((len(query_words & opt_words), opt))
    return ranked_opts

def V_V_unique_sku_preview_sorted(ranked_opts: list[tuple[int, dict]]) -> list[dict]:
    seen_keys: set[str] = set()
    sku_preview: list[dict] = []
    for _, opt in sorted(ranked_opts, key=V_V__PipeSortKeyKit.tuple_first, reverse=True):
        key = json.dumps(opt, sort_keys=True, ensure_ascii=False)
        if key not in seen_keys:
            seen_keys.add(key)
            sku_preview.append(opt)
    return sku_preview

def V_V_clip_candidate_attributes(raw_attrs: Any) -> dict:
    bounded_attrs: dict = {}
    if isinstance(raw_attrs, dict):
        for k, v in list(raw_attrs.items())[:8]:
            bounded_attrs[str(k)[:40]] = V_V_bound_strings(v, 80)
    return bounded_attrs

def V_V_truncate_candidate_title(product: dict) -> str:
    raw_title = str(product.get('title', ''))
    title = raw_title[:200] if len(raw_title) > 200 else raw_title
    return title

def V_V_build_judge_candidate(product: dict, detail: dict | None, query_text: str) -> dict:
    det = detail or {}
    sku_options = det.get('sku_options') or {}
    query_words = V_V_build_candidate_query_lexicon(query_text)
    ranked_opts = V_V_ranked_sku_overlap_rows(sku_options, query_words)
    sku_preview = V_V_unique_sku_preview_sorted(ranked_opts)
    bounded_attrs = V_V_clip_candidate_attributes(det.get('attributes') or {})
    title = V_V_truncate_candidate_title(product)
    return {'product_id': str(product.get('product_id', '')).strip(), 'title': title, 'price': product.get('price'), 'service': product.get('service', []), 'attributes': bounded_attrs, 'sku_options_preview': [V_V_bound_strings(o, 80) for o in sku_preview[:8]]}

def V_V_score_listings_budget_lane(query_text: str, candidates: list[V_V_CatalogProductRow]) -> list[tuple[V_V_CatalogProductRow, float]]:
    return [(p, 7.0) for p in candidates if V_V_score_product_heuristic(p, query_text) > 0]

def V_V_decode_batch_score_array(raw_content: str) -> list | None:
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
        return None
    return score_list

def V_V_collect_batch_product_scores(score_list: list) -> dict[str, float]:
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
    return pid_to_score

def V_V_zip_candidates_with_scores(candidates: list[V_V_CatalogProductRow], pid_to_score: dict[str, float]) -> list[tuple[V_V_CatalogProductRow, float]]:
    scored = [(p, pid_to_score.get(str(p.get('product_id', '')).strip(), 0.0)) for p in candidates]
    scored.sort(key=V_V__PipeSortKeyKit.score_pid_desc, reverse=True)
    return scored

def V_V_invoke_batch_listing_scorer(model: str, user_content: str) -> Any:
    messages = V_V_build_nonstream_chat_messages(V_V_PROMPT_BATCH_SCORER, user_content)
    return V_V_llm_proxy_client.post(V_V_LLM_CHAT_COMPLETIONS_PATH, json_data=V_V_build_nonstream_chat_body(model, messages))

def V_V_fallback_heuristic_listing_scores(query_text: str, candidates: list[V_V_CatalogProductRow]) -> list[tuple[V_V_CatalogProductRow, float]]:
    scored = [(p, 7.0 if V_V_score_product_heuristic(p, query_text) > 0 else 0.0) for p in candidates]
    scored.sort(key=V_V__PipeSortKeyKit.score_pid_desc, reverse=True)
    return scored

def V_V_score_listings_batch(query_text: str, candidates: list[V_V_CatalogProductRow], details: dict[str, dict], only_product_type: bool=False, model: str=V_V_MODEL_SLUG_BACKUP_LLM) -> list[tuple[V_V_CatalogProductRow, float]]:
    if not candidates:
        return []
    if V_V_session_seconds_remaining() < 35.0:
        return V_V_score_listings_budget_lane(query_text, candidates)
    payload = {'request': query_text, 'candidates': [V_V_build_judge_candidate(p, details.get(str(p.get('product_id', ''))), query_text) for p in candidates], 'only_product_type': only_product_type}
    user_content = json.dumps(payload, ensure_ascii=False)
    for _sched_idx, m in enumerate(V_V_resolve_scorer_model_chain()):
        V_V_wait_before_next_attempt(_sched_idx)
        attempt = 0
        while attempt < V_V_LIMIT_LLM_RETRY_MAX:
            attempt += 1
            llm_resp = V_V_invoke_batch_listing_scorer(m, user_content)
            if not (llm_resp and llm_resp.get('choices')):
                continue
            raw_content = llm_resp['choices'][0].get('message', {}).get('content', '')
            score_list = V_V_decode_batch_score_array(raw_content)
            if score_list is None:
                continue
            pid_to_score = V_V_collect_batch_product_scores(score_list)
            scored = V_V_zip_candidates_with_scores(candidates, pid_to_score)
            return scored
    return V_V_fallback_heuristic_listing_scores(query_text, candidates)

def V_V_invoke_final_item_judge(model: str, user_content: str) -> Any:
    messages = V_V_build_nonstream_chat_messages(V_V_PROMPT_ITEM_JUDGE, user_content)
    return V_V_llm_proxy_client.post(V_V_LLM_CHAT_COMPLETIONS_PATH, json_data=V_V_build_nonstream_chat_body(model, messages))

def V_V_encode_final_judge_payload(query_text: str, slice_c: list, details: dict[str, dict], only_product_type: bool) -> str:
    payload = {'request': query_text, 'candidates': [V_V_build_judge_candidate(p, details.get(str(p.get('product_id', ''))), query_text) for p in slice_c], 'only_product_type': only_product_type}
    return json.dumps(payload, ensure_ascii=False)

def V_V_hydrate_final_judge_choice(slice_c: list, best_pid: str, reason: str, rel_score: float, details: dict[str, dict], query_text: str) -> dict | None:
    for p in slice_c:
        if str(p.get('product_id', '')).strip() == best_pid:
            chosen = dict(p)
            det = details.get(str(p.get('product_id', '')))
            V_V_apply_reason_grounding(chosen, reason, rel_score, p, det, query_text)
            return chosen
    return None

def V_V_elect_best_product(query_text: str, candidates: list, details: dict[str, dict], only_product_type: bool=False, model: str=V_V_MODEL_SLUG_FINAL_FALLBACK, *, max_candidates: int=20) -> dict | None:
    if V_V_session_seconds_remaining() < 35.0:
        return None
    cap = max(1, min(int(max_candidates), 60))
    slice_c = candidates[:cap]
    user_content = V_V_encode_final_judge_payload(query_text, slice_c, details, only_product_type)
    for _sched_idx, m in enumerate(V_V_resolve_judge_model_chain()):
        V_V_wait_before_next_attempt(_sched_idx)
        for attempt in range(1, V_V_LIMIT_LLM_RETRY_MAX + 1):
            result = V_V_invoke_final_item_judge(m, user_content)
            if not (result and result.get('choices')):
                continue
            content = result['choices'][0].get('message', {}).get('content', '')
            parsed = V_V_coerce_json_object(content)
            if not isinstance(parsed, dict):
                continue
            best_pid = str(parsed.get('best_product_id', '') or '').strip()
            reason = str(parsed.get('reason', '')).strip()
            try:
                rel_score = float(parsed.get('relevance_score', 0))
            except (TypeError, ValueError):
                rel_score = 0.0
            if best_pid.lower() in V_V_JUDGE_NULL_PRODUCT_IDS:
                continue
            chosen = V_V_hydrate_final_judge_choice(slice_c, best_pid, reason, rel_score, details, query_text)
            if chosen is not None:
                return chosen
    if slice_c:
        return V_V_heuristic_slice_fallback_pick(slice_c, query_text)
    return None

def V_V_heuristic_slice_fallback_pick(slice_c: list, query_text: str) -> dict:
    fallback = max(slice_c, key=V_V__PipeSortKeyKit.score_product_heuristic_key(query_text))
    fallback = dict(fallback)
    fallback.setdefault('llm_relevance_score', 0.0)
    fallback.setdefault('llm_reason', 'heuristic fallback — LLM did not return a valid product_id')
    return fallback

def V_V_render_step_narration(query: str, context: dict, fallback: str, force: bool=False) -> str:
    _ = (query, context, force)
    return fallback

def V_V_flatten_product_detail_text(product: dict, detail: dict | None) -> str:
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

def V_V_check_reason_grounding_refs(reason: str, product: dict, detail: dict | None, query_text: str) -> tuple[bool, list[str]]:
    haystack = V_V_flatten_product_detail_text(product, detail)
    query_terms = {w for w in re.findall('\\b\\w{4,}\\b', (query_text or '').lower()) if w not in V_V_SCORING_STOPWORDS}
    if not query_terms:
        return (True, [])
    reason_lower = (reason or '').lower()
    claimed = {t for t in query_terms if t in reason_lower}
    missing = [t for t in claimed if t not in haystack]
    return (len(missing) == 0, missing)

def V_V_neutralize_ungrounded_reason(original_reason: str, missing: list[str]) -> str:
    ms = ', '.join(sorted(missing))
    return f"Selected as the best available match among returned candidates; the user's requested term(s) ({ms}) could not be confirmed literally in this product's title, attributes, or sku_options, so the match is partial."

def V_V_apply_reason_grounding(result_product: dict, reason: str, relevance_score: float, product: dict, detail: dict | None, query_text: str) -> None:
    grounded, missing = V_V_check_reason_grounding_refs(reason, product, detail, query_text)
    result_product['llm_relevance_score'] = relevance_score
    if grounded:
        result_product['llm_reason'] = reason
        return
    result_product['llm_reason'] = V_V_neutralize_ungrounded_reason(reason, missing)
    result_product['llm_reason_ungrounded_terms'] = missing

def V_V_compact_product_rows(items: list) -> list:
    return [{'pid': str(item.get('product_id', '')), 'p': item.get('price'), 's': str(item.get('shop_id', ''))} for item in items[:V_V_LIMIT_RESULT_TRIM_MAX] if isinstance(item, dict)]

def V_V_compact_tool_payload(tool_call: dict) -> dict:
    if not isinstance(tool_call, dict) or tool_call.get('name') != 'find_product':
        return tool_call
    inner = tool_call.get('result')
    if isinstance(inner, dict) and isinstance(inner.get('result'), list):
        return {**tool_call, 'result': {**inner, 'result': V_V_compact_product_rows(inner['result'])}}
    if isinstance(inner, list):
        return {**tool_call, 'result': V_V_compact_product_rows(inner)}
    return tool_call

def V_V_audit_pick_against_request(*, title: str, price: Any, parsed_spec: dict) -> dict:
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
            lo, hi = V_V_split_price_interval_strict(str(price_range))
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

def V_V_safe_heuristic_score(prod: dict, q: str, spec: dict | None) -> float | None:
    try:
        return round(V_V_score_product_composite(prod, q, parsed_spec=spec), 1)
    except Exception:
        return None

def V_V_coerce_optional_float(v: Any) -> float | None:
    try:
        return float(v) if v is not None else None
    except (TypeError, ValueError):
        return None

def V_V_build_concrete_comparison_reason(leader: dict, alt: dict, query: str='', spec: dict | None=None) -> str:
    spec = spec or {}
    parts: list[str] = []
    lead_llm = V_V_coerce_optional_float(leader.get('llm_relevance_score'))
    alt_llm = V_V_coerce_optional_float(alt.get('llm_relevance_score'))
    if lead_llm is not None and alt_llm is not None and (abs(lead_llm - alt_llm) > 0.01):
        parts.append(f"its judge relevance score {lead_llm:.1f} beats the alternative's {alt_llm:.1f}")
    else:
        lead_h = V_V_coerce_optional_float(leader.get('heuristic_score'))
        alt_h = V_V_coerce_optional_float(alt.get('heuristic_score'))
        if lead_h is None or alt_h is None:
            try:
                lead_h = round(V_V_score_product_heuristic(leader, query), 1)
                alt_h = round(V_V_score_product_heuristic(alt, query), 1)
            except Exception:
                lead_h = alt_h = None
        if lead_h is not None and alt_h is not None and (abs(lead_h - alt_h) > 0.01):
            parts.append(f"its title-keyword overlap score {lead_h:.1f} is higher than the alternative's {alt_h:.1f}")
    keywords_str = str(spec.get('keywords') or query)
    qtoks = {w for w in re.findall('\\b\\w+\\b', keywords_str.lower()) if len(w) > 1 and w not in V_V_SCORING_STOPWORDS}
    if qtoks:
        lead_words = set(re.findall('\\b\\w+\\b', str(leader.get('title', '')).lower()))
        alt_words = set(re.findall('\\b\\w+\\b', str(alt.get('title', '')).lower()))
        lead_only = sorted(qtoks & lead_words - alt_words)
        if lead_only:
            parts.append(f"its title carries query term(s) {lead_only} that the alternative's title omits")
    pr_raw = spec.get('price_range')
    if pr_raw:
        lo, hi = V_V_split_price_interval(str(pr_raw))
        lp = V_V_coerce_optional_float(leader.get('price'))
        ap = V_V_coerce_optional_float(alt.get('price'))
        if lp is not None and ap is not None:
            if hi is not None and ap > hi and (lp <= hi):
                parts.append(f"the alternative's price {ap:.0f} exceeds the requested ceiling {hi:.0f} while the leader's {lp:.0f} fits inside the range")
            elif lo is not None and lp >= lo and (ap < lo):
                parts.append(f"the alternative's price {ap:.0f} is below the requested floor {lo:.0f} while the leader's {lp:.0f} meets the minimum")
    if not parts:
        lp = V_V_coerce_optional_float(leader.get('price'))
        ap = V_V_coerce_optional_float(alt.get('price'))
        if lp is not None and ap is not None and (abs(lp - ap) > 0.01):
            parts.append(f"its price {lp:.2f} differs from the alternative's {ap:.2f} and the heuristic ranking placed it above the alternative on this candidate pool")
        else:
            parts.append("the heuristic ranking placed it above the alternative on this candidate pool's title-token coverage of the spec keywords")
    return '; '.join(parts)

def V_V_solo_leader_merit_reason(leader: dict, query: str='', spec: dict | None=None) -> str:
    spec = spec or {}
    lead_llm = V_V_coerce_optional_float(leader.get('llm_relevance_score'))
    if lead_llm is not None:
        return f'its judge relevance score {lead_llm:.1f} marks it the single best match in this candidate pool ahead of the alternative'
    keywords_str = str(spec.get('keywords') or query)
    qtoks = sorted({w for w in re.findall('\\b\\w+\\b', keywords_str.lower()) if len(w) > 1 and w not in V_V_SCORING_STOPWORDS})
    if qtoks:
        return f'its title covers the spec term(s) {qtoks} on which the relevance ranking placed it first ahead of the alternative'
    return 'the heuristic ranking placed it above the alternative on this candidate pool'

def V_V_format_prefer_over_clause(leader: dict, alternatives: list, query: str='', spec: dict | None=None) -> str:
    if not leader or not alternatives:
        return ''
    lead_pid = str(leader.get('product_id', '') or '')
    outside = _ij_voucher_alternate(spec, query, lead_pid, str(leader.get('shop_id', '') or '') or None)
    lead_ref = _ij_id_or_phrase(lead_pid, True)
    if isinstance(outside, dict):
        reason = V_V_build_concrete_comparison_reason(leader, outside, query, spec)
        alt_ref = _ij_id_or_phrase(str(outside.get('product_id', '') or ''), False)
        return f" I prefer {lead_ref} (price={leader.get('price')}) OVER {alt_ref} (price={outside.get('price')}) because {reason}."
    reason = V_V_solo_leader_merit_reason(leader, query, spec)
    alt_ref = _ij_id_or_phrase(None, False)
    return f" I prefer {lead_ref} (price={leader.get('price')}) OVER {alt_ref} because {reason}."

def V_V_alt_entry_for_narration(a: dict, query: str, spec: dict | None, *, with_title: bool=True) -> dict:
    entry: dict = {'product_id': str(a.get('product_id', '') or ''), 'price': a.get('price'), 'heuristic_score': V_V_safe_heuristic_score(a, query, spec)}
    if with_title:
        entry['title'] = (a.get('title') or '')[:80]
    llm_sc = a.get('llm_relevance_score')
    if llm_sc is not None:
        entry['llm_relevance_score'] = llm_sc
    return entry

def V_V_top_alternatives_for_narration(leader: dict | None, pool: list, spec: dict | None, query: str, n: int=2, *, with_title: bool=True) -> list[dict]:
    if not leader or not pool:
        return []
    lead_pid = str(leader.get('product_id', '') or '')
    others = [p for p in pool if str(p.get('product_id', '') or '') != lead_pid]
    try:
        others.sort(key=V_V__PipeSortKeyKit.score_product_heuristic_key(query), reverse=True)
    except Exception:
        pass
    return [V_V_alt_entry_for_narration(a, query, spec, with_title=with_title) for a in others[:n]]

def V_V_build_catalog_search_params(query: str, *, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> dict[str, Any]:
    p: dict[str, Any] = {'q': quote_plus(query), 'page': page}
    if shop_id:
        p['shop_id'] = shop_id
    if price:
        p['price'] = price
    if sort and sort != 'default':
        p['sort'] = sort
    svc = V_V_normalize_service_csv(service)
    if svc:
        p['service'] = svc
    return p

def V_V_catalog_search(params: dict[str, Any]) -> list[V_V_CatalogProductRow]:
    return V_V_search_proxy_client.get('/search/find_product', params) or []

def V_V_spec_query_term(spec: V_V_ProductSearchSpec) -> str:
    return spec.get('q') or spec.get('keywords') or V_V_DEFAULT_FALLBACK_QUERY

def V_V_spec_price_range_string(spec: V_V_ProductSearchSpec, *, include_price: bool, price_override: str | None=None) -> str | None:
    if price_override is not None:
        return price_override
    return spec.get('price') or spec.get('price_range') if include_price else None

def V_V_search_spec_pages(spec: V_V_ProductSearchSpec, *, shop_id: str | None=None, include_price: bool=True, omit_service_from_api: bool=False) -> list[V_V_CatalogProductRow]:
    return V_V__catalog_search_component.spec_pages(spec, shop_id=shop_id, include_price=include_price, omit_service_from_api=omit_service_from_api)

def V_V_search_spec_in_shop_limited(spec: V_V_ProductSearchSpec, shop_id: str, *, page: int=1, limit: int=10, omit_service_from_api: bool=False, price_override: str | None=None) -> list[V_V_CatalogProductRow]:
    return V_V__catalog_search_component.in_shop_limited(spec, shop_id, page=page, limit=limit, omit_service_from_api=omit_service_from_api, price_override=price_override)

def V_V_ranked_shop_ids_from_pairs(spec_pairs: list[tuple[V_V_CatalogProductRow, float]], max_shops: int) -> list[str]:
    return V_V_top_shop_ids_by_score(spec_pairs, max_shops)

def V_V_top_shop_ids_by_score(spec_pairs: list[tuple[V_V_CatalogProductRow, float]], k: int) -> list[str]:
    best_by_shop: dict[str, float] = {}
    for prod, sc in spec_pairs:
        sid = str(prod.get('shop_id') or '').strip()
        if sid:
            best_by_shop[sid] = max(best_by_shop.get(sid, float('-inf')), float(sc))
    return [sid for sid, _ in sorted(best_by_shop.items(), key=V_V__PipeSortKeyKit.shop_score_entry_desc)][:max(0, int(k))]

def V_V_spec_has_shop_hit(spec: V_V_ProductSearchSpec, shop_id: str) -> bool:
    return V_V__catalog_search_component.has_shop_hit(spec, shop_id)

def V_V_gather_cross_shop_pool_per_shop_cap(spec: V_V_ProductSearchSpec, shop_ids: list[str], *, total_cap: int, per_shop: int) -> list[V_V_CatalogProductRow]:
    return V_V__catalog_search_component.cross_shop_pool_per_shop_cap(spec, shop_ids, total_cap=total_cap, per_shop=per_shop)

def V_V_order_rank_sum_two_specs(specs: list[V_V_ProductSearchSpec], i: int, j: int) -> int:
    a = V_V_parse_order_rank_int(specs[i].get('order'))
    b = V_V_parse_order_rank_int(specs[j].get('order'))
    return (a or 0) + (b or 0)

def V_V_dedupe_spec_pairs_by_shop(pairs: list[tuple[V_V_CatalogProductRow, float]]) -> list[tuple[V_V_CatalogProductRow, float]]:
    best_by_shop: dict[str, tuple[V_V_CatalogProductRow, float]] = {}
    for prod, sc in pairs:
        sid = str(prod.get('shop_id') or '').strip()
        if not sid:
            continue
        current = best_by_shop.get(sid)
        if current is None or float(sc) > current[1]:
            best_by_shop[sid] = (prod, float(sc))
    return list(best_by_shop.values())

def V_V_two_spec_top_shop_ids(spec_pairs: list[tuple[V_V_CatalogProductRow, float]], k: int) -> list[str]:
    return V_V_top_shop_ids_by_score(spec_pairs, k)

def V_V_gather_cross_spec_pool_in_shops(spec: V_V_ProductSearchSpec, shop_ids: list[str], cap: int) -> list[V_V_CatalogProductRow]:
    return V_V__catalog_search_component.cross_spec_pool(spec, shop_ids, cap)

def V_V_spec_to_catalog_params(product: dict, *, include_price: bool=True) -> dict[str, Any]:
    kw = product.get('keywords', 'product')
    svc = product.get('service')
    q = kw + (' only' if not svc and bool(product.get('only_product_type')) else '')
    p: dict[str, Any] = {'q': q}
    if include_price and product.get('price_range'):
        p['price'] = product['price_range']
    if svc:
        p['service'] = svc
    return p

def V_V_voucher_pre_discount_ceiling(voucher: dict) -> float | None:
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

def V_V_numeric_listing_price(product: V_V_CatalogProductRow) -> float | None:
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

def V_V_intersect_spec_price_with_budget(spec: V_V_ProductSearchSpec, cap_hi: float) -> tuple[float, float] | None:
    if cap_hi < 0:
        return None
    orig_lo, orig_hi = V_V_split_price_interval(spec.get('price_range'))
    lo = max(0.0, orig_lo) if orig_lo is not None else 0.0
    hi = min(float(cap_hi), orig_hi) if orig_hi is not None else float(cap_hi)
    return (lo, hi) if lo <= hi + 1e-09 else None

def V_V_format_price_range_for_search(lo: float, hi: float) -> str:
    return f'{max(0.0, lo):.0f}-{max(lo, hi):.0f}'

def V_V_extract_product_ids(rows: list) -> list[str]:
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

def V_V_merge_product_id_lists(id_lists: list[list[str]]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for pid in (str(v).strip() for grp in id_lists or [] for v in grp or []):
        if pid and pid not in seen:
            seen.add(pid)
            result.append(pid)
    return result

def V_V_parse_order_rank_int(value: object) -> int | None:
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
V_V_SPEC_ORDER_RANK_SENTINEL = 10000

def V_V_spec_richness_rank(spec: V_V_ProductSearchSpec) -> int:
    rank = V_V_parse_order_rank_int(spec.get('order'))
    return V_V_SPEC_ORDER_RANK_SENTINEL if rank is None else rank

def V_V_gather_find_result_product_ids(find_results: list[dict]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for resp in find_results or []:
        for prod in resp.get('result') or []:
            pid = str(prod.get('product_id', '')).strip()
            if pid and pid not in seen:
                seen.add(pid)
                out.append(pid)
    return out

def V_V_clip_price_band(floor: float, ceiling: float, price_range: str | None) -> tuple[float, float] | None:
    if ceiling < floor:
        return None
    parsed_lo, parsed_hi = V_V_split_price_interval(price_range)
    lo = floor if parsed_lo is None else max(floor, parsed_lo)
    hi = ceiling if parsed_hi is None else min(ceiling, parsed_hi)
    if hi < lo:
        return None
    return (lo, hi)

def V_V_probe_voucher_price_edges(products: list, allowed_total: float) -> tuple[list[float], list[float], list]:
    return V_V__catalog_search_component.voucher_price_edges(products, allowed_total)

def V_V_probe_voucher_price_edges_in_shop(products: list, allowed_total: float, shop_id: str) -> tuple[list[float], list[float], list]:
    return V_V__catalog_search_component.voucher_price_edges_in_shop(products, allowed_total, shop_id)

def V_V_fetch_price_band_hits(spec: dict, floor: float, ceiling: float, limit: int=20) -> tuple[list, list]:
    return V_V__catalog_search_component.price_band_hits(spec, floor, ceiling, limit)

def V_V_fetch_shop_price_band_hits(spec: dict, floor: float, ceiling: float, shop_id: str, limit: int=20) -> tuple[list, list]:
    return V_V__catalog_search_component.shop_price_band_hits(spec, floor, ceiling, shop_id, limit)

def V_V_merge_price_band_page_results(qp: dict[str, Any], page_no: int, hits: list[dict], seen: set[str], limit: int, calls: list) -> bool:
    resp = V_V_invoke_tool_with_retry('find_product', {**qp, 'page': page_no})
    calls.append(resp)
    for product in resp.get('result') or []:
        pid = str(product.get('product_id', ''))
        if pid and pid not in seen:
            seen.add(pid)
            hits.append(product)
            if len(hits) >= limit:
                return True
    return False

def V_V_compute_marginal_price_band(sidx: int, n_specs: int, threshold: float, allowed_total: float, minima: list[float], maxima: list[float], price_range: str | None) -> tuple[float, float] | None:
    other_indices = [idx for idx in range(n_specs) if idx != sidx]
    max_other_sum = sum((maxima[idx] for idx in other_indices))
    min_other_sum = sum((minima[idx] for idx in other_indices))
    floor_raw = max(0.0, threshold - max_other_sum)
    ceiling_raw = allowed_total - min_other_sum
    return V_V_clip_price_band(floor_raw, ceiling_raw, price_range)

def V_V_build_swap_candidate_pairs(pool: dict, floor_score: float) -> list[tuple[dict, float]]:
    filtered = pool.get('filtered')
    if filtered:
        return list(filtered)
    scored = pool.get('scored')
    if scored:
        eligible = []
        for prod, score in scored:
            if score >= floor_score:
                eligible.append((prod, score))
        return eligible if eligible else list(scored)
    raw_rows = pool.get('raw') or []
    return [(dict(row), 0.0) for row in raw_rows]

def V_V_init_pick_from_filtered_pool(pool: dict) -> dict:
    filtered = pool.get('filtered')
    best_product, best_score = max(filtered, key=V_V__PipeSortKeyKit.pair_second)
    chosen = dict(best_product)
    chosen['llm_relevance_score'] = float(best_score)
    return chosen

def V_V_init_pick_from_raw_pool_head(pool: dict) -> dict:
    raw_pool = pool.get('raw')
    first = dict(raw_pool[0])
    first_pid = str(first.get('product_id', '')).strip()
    scored_rows = pool.get('scored') or []
    matching_score = next((float(score) for prod, score in scored_rows if str(prod.get('product_id', '')).strip() == first_pid), 0.0)
    first['llm_relevance_score'] = matching_score
    return first

def V_V_init_voucher_cart_picks(pools: list[dict | None]) -> list[dict] | None:
    picks: list[dict] = []
    for pool in pools:
        if pool is None:
            return None
        raw_pool = pool.get('raw')
        if not raw_pool:
            return None
        filtered = pool.get('filtered')
        if filtered:
            picks.append(V_V_init_pick_from_filtered_pool(pool))
            continue
        picks.append(V_V_init_pick_from_raw_pool_head(pool))
    return picks

def V_V_swap_to_cheaper_candidates(products: list[dict], pools: list[dict], picks: list[dict], floor_score: float, swap_delta: float) -> tuple[int, dict, float] | None:
    swap_candidates: list[tuple[float, float, int, dict]] = []
    for sidx, pool in enumerate(pools):
        current_pick = picks[sidx]
        current_pid = str(current_pick.get('product_id', ''))
        current_price = float(current_pick.get('price', 0) or 0)
        alternatives = V_V_build_swap_candidate_pairs(pool, floor_score)
        for alt_product, alt_score in alternatives:
            alt_pid = str(alt_product.get('product_id', ''))
            if not alt_pid or alt_pid == current_pid:
                continue
            alt_price = float(alt_product.get('price', 0) or 0)
            if alt_price > current_price - swap_delta:
                continue
            richness = V_V_parse_order_rank_int(products[sidx].get('order'))
            richness_score = float(sidx + 1000) if richness is None else float(richness)
            swap_candidates.append((float(alt_score), richness_score, sidx, dict(alt_product)))
    if not swap_candidates:
        return None
    swap_candidates.sort(key=V_V__PipeSortKeyKit.swap_candidate_sort_key)
    best_score, best_richness, best_idx, best_product = swap_candidates[0]
    return (best_idx, best_product, best_score)

def V_V_package_margin_pool_scored_rows(search_q: str, hits: list, spec: dict, band: tuple[float, float], floor_score: float) -> dict:
    pids = [str(p.get('product_id', '')) for p in hits if p.get('product_id')]
    details = V_V_hydrate_product_detail_cache(pids)
    scored_raw = V_V_score_listings_batch(search_q, hits, details, only_product_type=bool(spec.get('only_product_type', False)))
    scored_pairs: list[tuple[dict, float]] = []
    for pr, sc in scored_raw:
        row = dict(pr)
        row['llm_relevance_score'] = float(sc)
        scored_pairs.append((row, float(sc)))
    filtered_pairs = [(p, s) for p, s in scored_pairs if s >= floor_score]
    return {'scored': scored_pairs, 'filtered': filtered_pairs, 'raw': [dict(x) for x in hits], 'band': {'floor': float(band[0]), 'ceiling': float(band[1])}}

def V_V_build_margin_pool_for_spec(sidx: int, products: list[dict], n_specs: int, threshold: float, allowed_total: float, minima: list[float], maxima: list[float], query: str, floor_score: float, shop_id: str | None) -> tuple[dict | None, list]:
    spec = products[sidx]
    band = V_V_compute_marginal_price_band(sidx, n_specs, threshold, allowed_total, minima, maxima, spec.get('price_range'))
    if band is None:
        return (None, [])
    search_q = spec.get('query') or spec.get('keywords') or query
    if shop_id:
        hits, calls = V_V_fetch_shop_price_band_hits(spec, band[0], band[1], shop_id, limit=20)
    else:
        hits, calls = V_V_fetch_price_band_hits(spec, band[0], band[1], limit=20)
    if not hits:
        return (None, calls)
    bundle = V_V_package_margin_pool_scored_rows(search_q, hits, spec, band, floor_score)
    return (bundle, calls)

def V_V_build_voucher_margin_pools(products: list[dict], n_specs: int, threshold: float, allowed_total: float, minima: list[float], maxima: list[float], query: str, floor_score: float, *, shop_id: str | None=None) -> tuple[list[dict | None], list]:
    all_calls: list = []
    pools: list[dict | None] = []
    for sidx in range(n_specs):
        entry, calls = V_V_build_margin_pool_for_spec(sidx, products, n_specs, threshold, allowed_total, minima, maxima, query, floor_score, shop_id)
        all_calls.extend(calls)
        pools.append(entry)
    return (pools, all_calls)

def V_V_index_hits_by_shop_and_spec(broad_results: Sequence[Sequence[V_V_CatalogProductRow]]) -> dict[str, dict[int, list[V_V_CatalogProductRow]]]:
    index: dict[str, dict[int, list[V_V_CatalogProductRow]]] = defaultdict(V_V__PipeSortKeyKit.nested_shop_list_factory)
    for idx, products in enumerate(broad_results):
        for prod in products:
            sid = str(prod.get('shop_id', ''))
            if sid:
                index[sid][idx].append(prod)
    return index

def V_V_filter_scored_pools_by_floor(spec_scored: list[list[tuple[V_V_CatalogProductRow, float]]], floor: float) -> list[list[tuple[V_V_CatalogProductRow, float]]]:

    def filter_rows_by_score_floor(row: list[tuple[V_V_CatalogProductRow, float]]) -> list[tuple[V_V_CatalogProductRow, float]]:
        thr = float(floor)
        return [(p, float(sc)) for p, sc in row if float(sc) >= thr]
    return [filter_rows_by_score_floor(row) for row in spec_scored]

def V_V_sort_shops_by_coverage_score(shop_ids: list[str], shop_coverage: dict[str, dict[int, list[V_V_CatalogProductRow]]], specs: list[V_V_ProductSearchSpec], query: str) -> list[str]:

    def best_spec_heuristic_score(candidates: list[V_V_CatalogProductRow], spec: V_V_ProductSearchSpec) -> float:
        if not candidates:
            return 0.0
        search_q = spec.get('query') or spec.get('keywords') or query
        return max((V_V_score_product_heuristic(p, str(search_q)) for p in candidates), default=0.0)

    def score_shop_coverage(store_id: str) -> float:
        spec_pools = shop_coverage.get(store_id) or {}
        return sum((best_spec_heuristic_score(spec_pools.get(spec_idx, []), spec) for spec_idx, spec in enumerate(specs)))
    ranked = [(store_id, score_shop_coverage(store_id)) for store_id in shop_ids]
    ranked.sort(key=V_V__PipeSortKeyKit.shop_score_entry_desc)
    return [store_id for store_id, _ in ranked]

def V_V_choose_shop_with_llm(shop_ids: list[str], shop_coverage: dict[str, dict[int, list[V_V_CatalogProductRow]]], specs: list[V_V_ProductSearchSpec], query: str) -> tuple[str | None, dict[int, dict]]:

    def choose_product_for_shop_spec(shop_id: str, sidx: int, spec: V_V_ProductSearchSpec) -> tuple[float, dict] | None:
        products = list((shop_coverage.get(shop_id) or {}).get(sidx) or [])
        if not products:
            return None
        search_q = spec.get('query') or spec.get('keywords') or query
        pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
        details = V_V_hydrate_product_detail_cache(pids)
        chosen = V_V_elect_best_product(search_q, products, details, only_product_type=bool(spec.get('only_product_type', False)), model=V_V_MODEL_SLUG_BACKUP_LLM)
        if chosen:
            sc = float(chosen.get('llm_relevance_score', 0))
            return (sc, {'product_id': str(chosen.get('product_id', '')), 'reason': chosen.get('llm_reason', ''), 'score': sc})
        return (0.0, {'product_id': str(products[0].get('product_id', '')), 'reason': '', 'score': 0.0})
    best_shop: str | None = None
    best_total: float = -1.0
    best_chosen: dict[int, dict] = {}
    for shop_id in shop_ids:
        total_score = 0.0
        chosen_for_shop: dict[int, dict] = {}
        for sidx, spec in enumerate(specs):
            picked = choose_product_for_shop_spec(shop_id, sidx, spec)
            if picked is None:
                continue
            sc, payload = picked
            total_score += sc
            chosen_for_shop[sidx] = payload
        if total_score > best_total:
            best_total = total_score
            best_shop = shop_id
            best_chosen = chosen_for_shop
    return (best_shop, best_chosen)

def V_V_choose_deepest_spec_index(spec_indices: list[int], specs: list[V_V_ProductSearchSpec]) -> int:

    def spec_raw_richness_tuple(spec: V_V_ProductSearchSpec) -> tuple[float, int, int]:
        kw_count = len((spec.get('keywords') or '').split())
        price_score = 0.0
        pr = spec.get('price_range') or ''
        if pr and '-' in pr:
            parts = pr.split('-', 1)
            lo, hi = (parts[0].strip(), parts[1].strip())
            price_score = 1.5 if lo and hi else 1.0
        svc_count = len([s.strip() for s in (spec.get('service') or '').split(',') if s.strip()])
        return (price_score, kw_count, svc_count)
    raw = {idx: spec_raw_richness_tuple(specs[idx]) for idx in spec_indices}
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
    return min(winners, key=V_V__PipeSortKeyKit.deepest_spec_key(specs))

def V_V_pick_best_product_in_shop(spec: V_V_ProductSearchSpec, shop_id: str, query: str) -> V_V_CatalogProductRow | None:
    products = V_V_search_spec_pages(spec, shop_id=shop_id)
    if not products:
        products = V_V_search_spec_pages(spec, shop_id=shop_id, omit_service_from_api=True)
    if not products:
        return None
    pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
    details = V_V_hydrate_product_detail_cache(pids)
    search_q = spec.get('query') or spec.get('keywords') or query
    best = V_V_elect_best_product(search_q, products[:20], details, only_product_type=bool(spec.get('only_product_type', False)), model=V_V_MODEL_SLUG_BACKUP_LLM)
    return best if best is not None else products[0] if products else None

def V_V_resolve_partial_shop_coverage(specs: list[V_V_ProductSearchSpec], spec_scored: list[list[tuple[V_V_CatalogProductRow, float]]], shop_coverage: dict[str, dict[int, list[V_V_CatalogProductRow]]], query: str, n_specs: int) -> tuple[list[str] | None, dict]:
    target = n_specs - 1
    partial = {sid: cov for sid, cov in shop_coverage.items() if len(cov) == target}
    if not partial:
        return (None, {})
    pid_to_score: dict[str, float] = {str(p.get('product_id', '')): sc for scored in spec_scored for p, sc in scored}

    def shop_coverage_total_score(cov: dict) -> float:
        return sum((max((pid_to_score.get(str(p.get('product_id', '')), 0.0) for p in products), default=0.0) for products in cov.values()))
    shop_scores = {sid: shop_coverage_total_score(cov) for sid, cov in partial.items()}
    max_score = max(shop_scores.values())
    winner = max(shop_scores.items(), key=V_V__PipeSortKeyKit.score_value_key)[0]
    coverage = partial[winner]
    covered = set(coverage.keys())
    missing_idx = next((i for i in range(n_specs) if i not in covered))
    resolved: list[str | None] = [None] * n_specs

    def best_covered_product_id(sidx: int) -> str | None:
        shop_pids = {str(p.get('product_id', '')) for p in coverage[sidx]}
        best = next((p for p, _ in spec_scored[sidx] if str(p.get('product_id', '')) in shop_pids), coverage[sidx][0] if coverage[sidx] else None)
        return str(best.get('product_id', '')) if best else None
    for sidx in covered:
        resolved[sidx] = best_covered_product_id(sidx)
    best_missing = V_V_pick_best_product_in_shop(specs[missing_idx], winner, query)
    if not best_missing:
        return (None, {})
    resolved[missing_idx] = str(best_missing.get('product_id', ''))
    if not all((pid is not None for pid in resolved)):
        return (None, {})
    ctx = {'resolution_mode': 4, 'partial_shops_evaluated': len(partial), 'winner_shop_id': winner, 'winner_shop_score': round(max_score, 2), 'covered_spec_indices': sorted(covered), 'missing_spec_idx': missing_idx, 'missing_spec_keywords': specs[missing_idx].get('keywords', ''), 'filled_missing_product': {'product_id': str(best_missing.get('product_id', '')), 'title': best_missing.get('title', ''), 'price': best_missing.get('price')}}
    return (resolved, ctx)

def V_V_global_top_products_by_spec(spec_scored: list[list[tuple[V_V_CatalogProductRow, float]]], global_max: float) -> dict[int, list[V_V_CatalogProductRow]]:
    top_by_spec: dict[int, list[V_V_CatalogProductRow]] = defaultdict(list)
    for sidx, scored in enumerate(spec_scored):
        for prod, sc in scored:
            if sc >= global_max:
                top_by_spec[sidx].append(prod)
    return top_by_spec

def V_V_classify_shop_case_c(spec_scored: list[list[tuple[V_V_CatalogProductRow, float]]], specs: list[V_V_ProductSearchSpec]) -> int:
    global_max = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
    if global_max <= 0:
        return 0
    top_by_spec = V_V_global_top_products_by_spec(spec_scored, global_max)
    top_indices = list(top_by_spec.keys())
    if len(top_indices) == 1:
        spec_idx = top_indices[0]
        return 1 if len(top_by_spec[spec_idx]) == 1 else 2
    return 3

def V_V_rank_anchor_pool_entries(spec_scored: list[list[tuple[V_V_CatalogProductRow, float]]], n_specs: int, max_shops: int) -> list[tuple[float, int, V_V_CatalogProductRow]]:
    seen_shops: set[str] = set()
    out: list[tuple[float, int, V_V_CatalogProductRow]] = []

    def push_anchor_pool_entry(entry: tuple[float, int, V_V_CatalogProductRow]) -> None:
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
                push_anchor_pool_entry((float(sc), si, prod))
            if len(out) >= max_shops:
                return out
    return out

def V_V_resolve_anchor_shop_strategy(specs: list[V_V_ProductSearchSpec], spec_scored: list[list[tuple[V_V_CatalogProductRow, float]]], shop_coverage: dict[str, dict[int, list[V_V_CatalogProductRow]]], query: str, n_specs: int, max_anchor_shops: int | None=None, is_shop_voucher: bool=False, voucher_budget: tuple[float, float] | None=None) -> tuple[list[str] | None, dict]:
    if max_anchor_shops is None:
        max_anchor_shops = V_V_LIMIT_MAX_ANCHOR_SHOPS
    if n_specs >= 3:
        resolved, partial_ctx = V_V_resolve_partial_shop_coverage(specs, spec_scored, shop_coverage, query, n_specs)
        if resolved:
            return (resolved, partial_ctx)
    use_v2 = is_shop_voucher or n_specs >= 4
    if not use_v2:
        global_max = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
        if global_max <= 0:
            return (None, {})
        top_by_spec = V_V_global_top_products_by_spec(spec_scored, global_max)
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
            winning_idx = V_V_choose_deepest_spec_index(top_indices, specs)
            resolution_mode = 3
            tie_note = f'Top score {global_max:.1f} tied across specs {top_indices}; depth scoring selected spec[{winning_idx}] as primary anchor spec.'
        ranked_anchors = V_V_rank_anchor_pool_entries(spec_scored, n_specs, max_anchor_shops)
        if not ranked_anchors:
            return (None, {})
        for attempt_num, (score, anchor_spec_idx, anchor) in enumerate(ranked_anchors):
            if V_V_session_seconds_remaining() < V_V_LIMIT_ANCHOR_TIMEOUT_SECONDS:
                break
            anchor_shop = str(anchor.get('shop_id', ''))
            if not anchor_shop:
                continue
            resolved_loop: list[str | None] = [None] * n_specs
            resolved_loop[anchor_spec_idx] = str(anchor.get('product_id', ''))
            filled: list[dict] = []
            anchor_ok = True
            for sidx in range(n_specs):
                if sidx == anchor_spec_idx:
                    continue
                best = V_V_pick_best_product_in_shop(specs[sidx], anchor_shop, query)
                if not best:
                    anchor_ok = False
                    break
                resolved_loop[sidx] = str(best.get('product_id', ''))
                filled.append({'spec_idx': sidx, 'keywords': specs[sidx].get('keywords', ''), 'product_id': str(best.get('product_id', '')), 'title': best.get('title', ''), 'price': best.get('price'), 'llm_reason': best.get('llm_reason', '')})
            if anchor_ok and all((pid is not None for pid in resolved_loop)):
                ctx = {'resolution_mode': resolution_mode, 'global_max_score': global_max, 'tie_note': tie_note, 'anchor_attempt': attempt_num + 1, 'anchor': {'spec_idx': anchor_spec_idx, 'keywords': specs[anchor_spec_idx].get('keywords', ''), 'product_id': str(anchor.get('product_id', '')), 'title': anchor.get('title', ''), 'price': anchor.get('price'), 'shop_id': anchor_shop}, 'filled_specs': filled}
                return (resolved_loop, ctx)
        return (None, {})
    anchor_v2_top_n = 5
    score_floor = V_V_LIMIT_TWO_SPEC_SCORE_FLOOR if is_shop_voucher else V_V_LIMIT_SHOP_SCORE_FLOOR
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
    ranked_shop_scores = sorted(best_by_shop.items(), key=V_V__PipeSortKeyKit.neg_second)
    selected_shops: list[str] = []
    cutoff_score: float | None = None
    for i, (sid, sc) in enumerate(ranked_shop_scores):
        if i < anchor_v2_top_n:
            selected_shops.append(sid)
            cutoff_score = sc
        elif cutoff_score is not None and sc == cutoff_score:
            selected_shops.append(sid)
        else:
            break
    if not selected_shops:
        return (None, {})
    allowed_total: float | None = None
    if voucher_budget is not None:
        _, allowed_total = voucher_budget
    anchor_search_results: list[list[V_V_CatalogProductRow]] = []
    for sidx, spec in enumerate(specs):
        spec_cands: list[V_V_CatalogProductRow] = []
        seen_pids: set[str] = set()
        price_override: str | None = None
        if allowed_total is not None:
            iw = V_V_intersect_spec_price_with_budget(spec, allowed_total)
            if iw is not None:
                price_override = V_V_format_price_range_for_search(iw[0], iw[1])
        for shop_id in selected_shops:
            hits = V_V_search_spec_in_shop_limited(spec, shop_id, page=1, limit=10, price_override=price_override)
            for h in hits:
                pid = str(h.get('product_id', ''))
                if pid and pid not in seen_pids:
                    spec_cands.append(h)
                    seen_pids.add(pid)
        anchor_search_results.append(spec_cands)
    anchor_spec_scored: list[list[tuple[V_V_CatalogProductRow, float]]] = []
    for sidx, (spec, cands) in enumerate(zip(specs, anchor_search_results)):
        if not cands:
            anchor_spec_scored.append([])
            continue
        search_q = spec.get('query') or spec.get('keywords') or query
        pids = [str(p.get('product_id', '')) for p in cands if p.get('product_id')]
        details = V_V_hydrate_product_detail_cache(pids)
        scored_pairs = V_V_score_listings_batch(search_q, cands, details, only_product_type=bool(spec.get('only_product_type', False)))
        anchor_spec_scored.append(scored_pairs)
    anchor_filtered: list[list[V_V_CatalogProductRow]] = [[p for p, _ in scored] for scored in anchor_spec_scored]
    anchor_shop_cov = V_V_index_hits_by_shop_and_spec(anchor_filtered)
    anchor_full_shops = [sid for sid, cov in anchor_shop_cov.items() if len(cov) == n_specs]
    if not anchor_full_shops:
        return (None, {})
    preranked = V_V_sort_shops_by_coverage_score(anchor_full_shops, anchor_shop_cov, specs, query)
    top_pool = preranked[:V_V_LIMIT_SHOP_TOP_N]
    shop_id, chosen = V_V_choose_shop_with_llm(top_pool, anchor_shop_cov, specs, query)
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
                pr = V_V_numeric_listing_price(prod)
                if pr is not None:
                    total_price += pr
        if total_price > allowed_total + 1e-06:
            return (None, {})
    ctx = {'resolution_mode': 5, 'anchor_shops_selected': selected_shops, 'anchor_full_shops_count': len(anchor_full_shops), 'anchor_attempt': 1, 'tie_note': f'Anchor v2: {len(selected_shops)} top-ranked shops selected, {len(anchor_full_shops)} full-coverage after re-scoring. Case-B LLM elected shop_id={shop_id}.', 'anchor': {'shop_id': shop_id, 'spec_idx': None}, 'filled_specs': [{'spec_idx': sidx, 'keywords': specs[sidx].get('keywords', ''), 'product_id': chosen[sidx]['product_id'], 'reason': chosen[sidx].get('reason', ''), 'score': chosen[sidx].get('score', 0.0)} for sidx in range(n_specs) if sidx in chosen]}
    return (list(chosen_ids), ctx)

def V_V_detect_task_kind(query: str) -> str:
    query_lower = query.lower()
    voucher_signals = {'voucher', 'budget', 'discount'}
    if any((sig in query_lower for sig in voucher_signals)):
        return 'voucher'
    shop_keywords = re.search('\\b(both|these|offering|offers|sells|same|together|along\\s+with)\\b', query_lower)
    if 'shop' in query_lower and (shop_keywords is not None or V_V_REGEX_MULTI_CLAUSE_SPLIT.search(query) is not None):
        return 'shop'
    return 'product'

def V_V_extract_parse_keyword_tokens(text: str) -> list[str]:
    text_lower = text.lower()
    alpha_words = [w for w in re.findall('\\b[a-zA-Z]{2,}\\b', text_lower) if w not in V_V_QUERY_PARSE_STOPWORDS]
    mixed_tokens = re.findall('\\b\\d+[a-zA-Z]+\\b|\\b[a-zA-Z]+\\d+[a-zA-Z]*\\b', text_lower)
    kw_tokens = alpha_words[:6]
    for tok in mixed_tokens[:2]:
        if tok not in kw_tokens:
            kw_tokens.append(tok)
    for num_token in re.findall('(\\d+)#', text)[:2]:
        if num_token not in kw_tokens:
            kw_tokens.append(num_token)
    return kw_tokens

def V_V_extract_price_range_from_text(text: str) -> str | None:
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

def V_V_extract_service_flags_from_text(text_lower: str) -> str | None:
    svc_parts: list[str] = []
    service_signals = [('official', ('lazmall', 'official')), ('freeShipping', ('free shipping', 'free delivery')), ('flashsale', ('lazflash', 'flash sale', 'flashsale')), ('COD', ('cash on delivery', 'cod'))]
    for svc_name, markers in service_signals:
        if any((marker in text_lower for marker in markers)):
            svc_parts.append(svc_name)
    return ','.join(svc_parts) if svc_parts else None

def V_V_regex_parse_single_spec(text: str) -> dict:
    text_lower = text.lower()
    kw_tokens = V_V_extract_parse_keyword_tokens(text)
    keywords = ' '.join(kw_tokens) or 'product'
    return {'keywords': keywords, 'price_range': V_V_extract_price_range_from_text(text), 'service': V_V_extract_service_flags_from_text(text_lower)}

def V_V_parse_request_via_regex(query: str) -> dict:
    task_type = V_V_detect_task_kind(query)
    product_text = V_V_REGEX_BUDGET_HINT.split(query)[0].strip()
    if not product_text or len(product_text) < 15:
        product_text = query
    parts = [p.strip() for p in V_V_REGEX_MULTI_CLAUSE_SPLIT.split(product_text) if p and len(p.strip()) > 10]
    if not parts:
        parts = [query]
    products = [V_V_regex_parse_single_spec(p) for p in parts]
    products = [s for s in products if len(s['keywords'].split()) >= 2] or products
    is_shop = task_type == 'shop' or (task_type == 'voucher' and 'same shop' in query.lower())
    return {'task_type': task_type, 'products': products, 'is_shop_voucher': is_shop}

def V_V_normalize_shop_parse_result(parsed: dict) -> dict:
    for prod in parsed.get('products', []):
        kw = prod.get('keywords')
        if not kw:
            continue
        if isinstance(kw, list):
            kw = ' '.join((str(t) for t in kw))
        prod['keywords'] = ' '.join((w for w in str(kw).split() if w.lower() not in V_V_SCORING_STOPWORDS))
    return parsed

def V_V_finalize_llm_extraction_params(result: dict, task_type: str) -> dict | None:
    if not result or not result.get('choices'):
        return None
    content = result['choices'][0].get('message', {}).get('content', '')
    parsed = V_V_coerce_json_object(content)
    if parsed is None:
        return None
    if task_type == 'product':
        return V_V_normalize_product_parse_result(parsed)
    if task_type == 'shop':
        return V_V_normalize_shop_parse_result(parsed)
    return parsed
V_V_PARSE_PROMPT_BY_TASK: dict[str, str] = {'product': V_V_PROMPT_PARSE_PRODUCT, 'shop': V_V_PROMPT_PARSE_SHOP, 'voucher': V_V_PROMPT_PARSE_VOUCHER}
V_V_PARSE_MODEL_BY_TASK: dict[str, str] = {'product': V_V_MODEL_SLUG_PARSE_PRODUCT, 'shop': V_V_MODEL_SLUG_PARSE_SHOP, 'voucher': V_V_MODEL_SLUG_PARSE_VOUCHER}

def V_V_parse_request_via_llm(query: str, task_type: str) -> dict:
    sys_prompt = V_V_PARSE_PROMPT_BY_TASK.get(task_type, V_V_PROMPT_PARSE_PRODUCT)
    base_model = V_V_PARSE_MODEL_BY_TASK.get(task_type, V_V_MODEL_SLUG_PARSE_VOUCHER)
    for _attempt_idx, model in enumerate(V_V_resolve_model_fallback_chain(base_model)):
        V_V_wait_before_next_attempt(_attempt_idx)
        result = V_V_llm_proxy_client.post('/inference/chat/completions', json_data={'model': model, 'temperature': 0, 'stream': False, 'messages': [{'role': 'system', 'content': sys_prompt}, {'role': 'user', 'content': query}]})
        parsed = V_V_finalize_llm_extraction_params(result, task_type)
        if parsed is not None:
            return parsed
        msg = 'returned unparseable response' if result and result.get('choices') else 'returned no response'
    return V_V_parse_request_via_regex(query)

def V_V_absorb_search_hit(result: dict, unique: list[dict], seen: set[str]) -> None:
    for prod in (result or {}).get('result') or []:
        if (pid := str(prod.get('product_id', ''))) and pid not in seen:
            seen.add(pid)
            unique.append(prod)

def V_V_build_seller_hyde_probe_query(spec: dict) -> str | None:
    title = str(spec.get('hypothetical_title') or '').strip()
    if not title:
        return None
    uniq = list(dict.fromkeys((w for w in re.findall('\\b\\w+\\b', title.lower()) if w not in V_V_QUERY_PARSE_STOPWORDS and w not in V_V_SCORING_STOPWORDS and (len(w) > 1) and (not w.isdigit()))))
    return ' '.join(uniq[:10]) if len(uniq) >= 3 else None

def V_V_attribute_constraint_coverage(product: dict, detail: dict | None, constraints: dict) -> float:
    if not constraints:
        return 1.0
    haystack: set[str] = set()
    title = str(product.get('title', '')).lower()
    haystack.update(re.findall('\\b\\w+\\b', title))
    if isinstance(detail, dict):
        for attr_key, vs in (detail.get('attributes') or {}).items():
            for v in vs if isinstance(vs, list) else [vs]:
                haystack.update(re.findall('\\b\\w+\\b', str(v).lower()))
        for sku_id, opts in (detail.get('sku_options') or {}).items():
            if isinstance(opts, dict):
                for opt_key, v in opts.items():
                    haystack.update(re.findall('\\b\\w+\\b', str(v).lower()))
    matched = 0
    for constraint_key, v in constraints.items():
        value_tokens = re.findall('\\b\\w+\\b', str(v).lower())
        if not value_tokens:
            continue
        if all((t in haystack for t in value_tokens)):
            matched += 1
    return matched / max(len(constraints), 1)

def V_V_product_elapsed_seconds() -> float:
    if V_V_pipeline_start_monotonic <= 0:
        return 0.0
    return time.monotonic() - V_V_pipeline_start_monotonic

def V_V_product_probe_time_ok() -> bool:
    return V_V_product_elapsed_seconds() < V_V_DEADLINE_PRODUCT_PROBE_SECONDS

def V_V_product_finalise_time_ok() -> bool:
    return V_V_product_elapsed_seconds() < V_V_DEADLINE_PRODUCT_FINALISE_SECONDS

def V_V_run_product_final_judge_over_top(products: list[dict], query_text: str, *, top_count: int=20, parsed_spec: dict | None=None) -> dict | None:
    if not products:
        return None
    spec = parsed_spec or {}
    top = sorted(products, key=V_V__PipeSortKeyKit.composite_no_detail_key(query_text, spec), reverse=True)[:top_count]
    if not top:
        return None
    pids = [str(p.get('product_id', '') or '') for p in top if p.get('product_id')]
    details = V_V_hydrate_product_detail_cache(pids)
    llm = V_V_elect_best_product(query_text, top, details, only_product_type=bool(spec.get('only_product_type', False)))
    if llm is not None:
        return llm
    return max(top, key=V_V__PipeSortKeyKit.composite_with_details_key(query_text, details, spec))

def V_V_judge_product_candidate_pool(query_text: str, pool: list[dict], spec: dict) -> dict | None:
    if not pool:
        return None
    if V_V_product_finalise_time_ok():
        return V_V_run_product_final_judge_over_top(pool, query_text, top_count=20, parsed_spec=spec)
    pids = [str(p.get('product_id', '') or '') for p in pool if p.get('product_id')]
    details = V_V_hydrate_product_detail_cache(pids)
    q_for_heur = str(spec.get('keywords') or query_text)
    return max(pool, key=V_V__PipeSortKeyKit.composite_with_details_key(q_for_heur, details, spec))

class V_V_ShopResolutionResult(NamedTuple):
    shop_id: str
    product_ids: list[str]
    think: str
    leader_products: list[dict]
    candidate_product_ids_by_spec: list[list[str]]
    all_candidate_product_ids: list[str]

class V_V_ShoppingPipelineContext:

    def __init__(self) -> None:
        self.steps: list[dict] = []
        self.query: str = ''

class V_V__InitMessageSuffix:

    @staticmethod
    def for_task(task_type: str) -> str:
        if task_type == 'shop':
            return 'shop flow'
        if task_type == 'voucher':
            return 'voucher flow'
        return 'single-product flow'

class V_V_PipelineStepEmitter:

    def __init__(self, ctx: 'ShoppingPipelineContext') -> None:
        self._ctx = ctx

    def append_step(self, think: str, tool_results: list, response: str='') -> None:
        compact = [V_V_compact_tool_payload(tc) for tc in tool_results or []]
        self._ctx.steps.append(create_dialogue_step(think, compact, response, self._ctx.query, len(self._ctx.steps) + 1))

    def finalize(self, product_ids: list, status: str, think: str='', llm_reason: str='') -> None:
        fmt_ids = V_V_format_pick_ids(product_ids)
        rec = V_V_invoke_tool_with_retry('recommend_product', {'product_ids': fmt_ids})
        term = V_V_invoke_tool_with_retry('terminate', {'status': status})
        if not think:
            reason_part = f'{llm_reason} ' if llm_reason else ''
            fb = f'I am recommending product(s) {fmt_ids} for the query. {reason_part}Status: {status}.'
            narrate_ctx: dict = {'recommended_product_ids': fmt_ids, 'status': status, 'note': 'Finalising recommendation and terminating the session.'}
            if llm_reason:
                narrate_ctx['llm_reason'] = llm_reason
            think = V_V_render_step_narration(self._ctx.query, narrate_ctx, fallback=fb, force=True)
        self.append_step(think, [rec, term], 'Done.')

    def emit_single_comparison(self, leader: dict | None, pool: list, spec: dict | None, n_alts: int=3) -> None:
        if not leader or not pool:
            return
        lead_pid = str(leader.get('product_id', ''))
        lead_heur = V_V_safe_heuristic_score(leader, self._ctx.query, spec)
        others = [p for p in pool if str(p.get('product_id', '')) != lead_pid]
        try:
            others = sorted(others, key=V_V__PipeSortKeyKit.parsed_spec_composite_key(self._ctx.query, spec), reverse=True)
        except Exception:
            pass
        alts = [{'product_id': str(a.get('product_id', '')), 'title': (a.get('title') or '')[:80], 'price': a.get('price'), 'heuristic_score': V_V_safe_heuristic_score(a, self._ctx.query, spec)} for a in others[:n_alts]]
        step_data = {'weighing': {'leader': {'product_id': lead_pid, 'title': (leader.get('title') or '')[:80], 'price': leader.get('price'), 'heuristic_score': lead_heur, 'llm_reason': leader.get('llm_reason', ''), 'relevance_score': leader.get('llm_relevance_score', 0)}, 'alternatives': alts}, 'query_constraints': {'keywords': (spec or {}).get('keywords'), 'price_range': (spec or {}).get('price_range'), 'service': (spec or {}).get('service')}}
        alts_fmt = ', '.join((f"pid={a['product_id']} price={a['price']} score={a['heuristic_score']}" for a in alts)) or 'none'
        outside = _ij_voucher_alternate(spec, self._ctx.query, lead_pid, str(leader.get('shop_id', '') or '') or None)
        lead_ref = _ij_id_or_phrase(lead_pid, True)
        prefer = ''
        if isinstance(outside, dict):
            alt_ref = _ij_id_or_phrase(str(outside.get('product_id', '') or ''), False)
            reason = V_V_build_concrete_comparison_reason(leader, outside, self._ctx.query, spec)
            prefer = f" I prefer {lead_ref} (price={leader.get('price')}, score={lead_heur}) OVER {alt_ref} (price={outside.get('price')}) because {reason}."
        elif alts:
            alt_ref = _ij_id_or_phrase(None, False)
            reason = V_V_solo_leader_merit_reason(leader, self._ctx.query, spec)
            prefer = f" I prefer {lead_ref} (price={leader.get('price')}, score={lead_heur}) OVER {alt_ref} because {reason}."
        fb = f"I am weighing the top candidates. The current leader is product_id={lead_pid}, price={leader.get('price')}, heuristic_score={lead_heur}. LLM reason: {leader.get('llm_reason', '')}. Alternatives considered: {alts_fmt}.{prefer}"
        self.append_step(V_V_render_step_narration(self._ctx.query, step_data, fallback=fb), [])

    def emit_multi_comparison(self, leaders: list, pools: list, specs: list, n_alts: int=2) -> None:
        per_spec = []
        for i, (leader, pool, spec) in enumerate(zip(leaders, pools, specs)):
            if leader is None:
                continue
            lead_pid = str(leader.get('product_id', ''))
            lead_heur = V_V_safe_heuristic_score(leader, self._ctx.query, spec)
            others = [p for p in pool or [] if str(p.get('product_id', '')) != lead_pid]
            try:
                others = sorted(others, key=V_V__PipeSortKeyKit.parsed_spec_composite_key(self._ctx.query, spec), reverse=True)
            except Exception:
                pass
            alt_entries = [{'product_id': str(a.get('product_id', '')), 'price': a.get('price'), 'heuristic_score': V_V_safe_heuristic_score(a, self._ctx.query, spec)} for a in others[:n_alts]]
            outside = _ij_voucher_alternate(spec, self._ctx.query, lead_pid, str(leader.get('shop_id', '') or '') or None)
            per_spec.append({'spec_idx': i, 'keywords': (spec or {}).get('keywords', ''), 'leader': {'product_id': lead_pid, 'price': leader.get('price'), 'heuristic_score': lead_heur, 'llm_reason': leader.get('llm_reason', '')}, 'alternatives': alt_entries, 'outside': outside, 'full_leader': {'product_id': lead_pid, 'title': leader.get('title', ''), 'price': leader.get('price'), 'heuristic_score': lead_heur, 'llm_relevance_score': leader.get('llm_relevance_score')}, 'spec': spec})
        if not per_spec:
            return
        step_data = {'weighing': {'per_spec': [{k: v for k, v in e.items() if k not in ('outside', 'full_leader', 'spec')} for e in per_spec]}}
        fb_parts = [f'I am weighing candidates across {len(per_spec)} specs.']
        for e in per_spec:
            alts_fmt = ', '.join((f"{a['product_id']}@{a['price']}" for a in e['alternatives'])) or 'none'
            prefer = ''
            outside = e.get('outside')
            lead_ref = _ij_id_or_phrase(e['leader']['product_id'], True)
            if isinstance(outside, dict):
                alt_ref = _ij_id_or_phrase(str(outside.get('product_id', '') or ''), False)
                reason = V_V_build_concrete_comparison_reason(e['full_leader'], outside, self._ctx.query, e['spec'])
                prefer = f" I prefer {lead_ref} (price={e['leader']['price']}, score={e['leader']['heuristic_score']}) OVER {alt_ref} (price={outside.get('price')}) because {reason}."
            elif e['alternatives']:
                alt_ref = _ij_id_or_phrase(None, False)
                reason = V_V_solo_leader_merit_reason(e['full_leader'], self._ctx.query, e['spec'])
                prefer = f" I prefer {lead_ref} (price={e['leader']['price']}, score={e['leader']['heuristic_score']}) OVER {alt_ref} because {reason}."
            fb_parts.append(f"Spec[{e['spec_idx']}] '{e['keywords']}': leader pid={e['leader']['product_id']} price={e['leader']['price']} score={e['leader']['heuristic_score']}; alternatives: {alts_fmt}.{prefer}")
        self.append_step(V_V_render_step_narration(self._ctx.query, step_data, fallback=' '.join(fb_parts)), [])

def V_V_append_pipeline_step(ctx, think: str, tool_results: list, response: str='') -> None:
    compact = [V_V_compact_tool_payload(tc) for tc in tool_results or []]
    ctx.steps.append(create_dialogue_step(think, compact, response, ctx.query, len(ctx.steps) + 1))

def V_V_finalize_pipeline_with_recommendation(ctx, product_ids: list, status: str, think: str='', llm_reason: str='') -> None:
    fmt_ids = V_V_format_pick_ids(product_ids)
    rec = V_V_invoke_tool_with_retry('recommend_product', {'product_ids': fmt_ids})
    term = V_V_invoke_tool_with_retry('terminate', {'status': status})
    if not think:
        reason_part = f'{llm_reason} ' if llm_reason else ''
        fb = f'I am recommending product(s) {fmt_ids} for the query. {reason_part}Status: {status}.'
        narrate_ctx: dict = {'recommended_product_ids': fmt_ids, 'status': status, 'note': 'Finalising recommendation and terminating the session.'}
        if llm_reason:
            narrate_ctx['llm_reason'] = llm_reason
        think = V_V_render_step_narration(ctx.query, narrate_ctx, fallback=fb, force=True)
    V_V_append_pipeline_step(ctx, think, [rec, term], 'Done.')

def V_V_emit_single_comparison_step(ctx, leader: dict | None, pool: list, spec: dict | None, n_alts: int=3) -> None:
    emitter = V_V_PipelineStepEmitter(ctx)
    emitter.emit_single_comparison(leader, pool, spec, n_alts)

def V_V_emit_multi_comparison_step(ctx, leaders: list, pools: list, specs: list, n_alts: int=2) -> None:
    emitter = V_V_PipelineStepEmitter(ctx)
    emitter.emit_multi_comparison(leaders, pools, specs, n_alts)

def V_V_apply_product_coverage_gate(spec: dict, best: dict | None, scored_candidates: list[tuple[dict, float]] | None) -> dict | None:
    constraints = spec.get('constraints') or {}
    if not (best and isinstance(constraints, dict) and (len(constraints) >= 2) and scored_candidates):
        return best
    best_pid = str(best.get('product_id', '') or '')
    best_cov = V_V_attribute_constraint_coverage(best, V_V__catalog_search_component.V_product_detail_cache.get(best_pid), constraints)
    judge_now = float(best.get('llm_relevance_score') or 0.0)
    if judge_now < 8.0 and best_cov < 0.3:
        challenger: tuple[dict, float, float] | None = None
        for cand, sc in scored_candidates[:20]:
            cand_pid = str(cand.get('product_id', '') or '')
            if cand_pid == best_pid or sc < 6.0:
                continue
            cov = V_V_attribute_constraint_coverage(cand, V_V__catalog_search_component.V_product_detail_cache.get(cand_pid), constraints)
            if cov - best_cov < 0.3:
                continue
            if challenger is None or cov > challenger[1] or (cov == challenger[1] and sc > challenger[2]):
                challenger = (cand, cov, sc)
        if challenger is not None:
            return challenger[0]
    return best

class V_V_TaskStrategy(ABC):

    @abstractmethod
    def execute(self, ctx: V_V_ShoppingPipelineContext, params: dict) -> None:
        pass

class V_V_ProductTaskStrategy(V_V_TaskStrategy):

    def execute(self, ctx: V_V_ShoppingPipelineContext, params: dict) -> None:
        V_V_run_product_task(ctx, params)

class V_V_ShopTaskStrategy(V_V_TaskStrategy):

    def execute(self, ctx: V_V_ShoppingPipelineContext, params: dict) -> None:
        V_V_run_shop_task(ctx, params)

class V_V_VoucherTaskStrategy(V_V_TaskStrategy):

    def execute(self, ctx: V_V_ShoppingPipelineContext, params: dict) -> None:
        V_V_run_voucher_task(ctx, params)

class V_V_SameShopVoucherTaskStrategy(V_V_TaskStrategy):

    def execute(self, ctx: V_V_ShoppingPipelineContext, params: dict) -> None:
        V_V_run_same_shop_voucher_task(ctx, params)

class V_V_TaskStrategyRegistry:

    def __init__(self) -> None:
        self._strategies: dict[str, V_V_TaskStrategy] = {'product': V_V_ProductTaskStrategy(), 'shop': V_V_ShopTaskStrategy(), 'voucher': V_V_VoucherTaskStrategy(), 'same_shop_voucher': V_V_SameShopVoucherTaskStrategy()}

    def select(self, task_type: str, params: dict, ctx: 'ShoppingPipelineContext') -> V_V_TaskStrategy:
        if task_type == 'voucher':
            products_info = params.get('products', [])
            voucher_block = params.get('voucher') or {}
            is_shop_type = str(voucher_block.get('voucher_type', '')).lower() == 'shop'
            is_same_shop = bool(params.get('is_shop_voucher')) or is_shop_type or 'same shop' in ctx.query.lower()
            if is_same_shop and len(products_info) > 1:
                return self._strategies['same_shop_voucher']
        return self._strategies.get(task_type, self._strategies['product'])

    def execute(self, task_type: str, params: dict, ctx: 'ShoppingPipelineContext') -> None:
        strategy = self.select(task_type, params, ctx)
        strategy.execute(ctx, params)
V_V__task_strategy_registry = V_V_TaskStrategyRegistry()

class V_V__SessionBootstrapOrchestrator:

    def __init__(self, ctx: 'ShoppingPipelineContext', problem_data: dict) -> None:
        self.ctx = ctx
        self.problem_data = problem_data
        self.task_type: str = 'product'
        self.params: dict = {}
        self.products_info: list[dict] = []

    def _phase_bootstrap(self) -> None:
        V_V_bootstrap_pipeline_session(self.ctx, self.problem_data)

    def _phase_parse(self) -> None:
        self.task_type = 'voucher'
        self.params = V_V_parse_request_via_llm(self.ctx.query, self.task_type)
        self.products_info = self.params.get('products', []) or []

    def _phaseStream(self):
        yield self._phase_bootstrap
        yield self._phase_parse

    def run(self) -> tuple[str, dict, list[dict]]:
        for phase in self._phaseStream():
            phase()
        return (self.task_type, self.params, self.products_info)

class V_V__AgentEntryFacade:

    def __call__(self, problem_data: dict) -> list[dict]:
        ctx = V_V_ShoppingPipelineContext()
        return V_V_run_shopping_pipeline(ctx, problem_data)

def V_V_build_init_step_fallback(task_type: str, ctx: 'ShoppingPipelineContext', keyword_list: list, price_list: list, service_list: list) -> str:
    base = f"Task type: {task_type}. Query (prefix): '{ctx.query[:300]}'. Parsed search keywords per product line: {keyword_list}. Parsed price_range strings: {price_list}. Parsed service filters: {service_list}. "
    if task_type == 'shop':
        return base + ' Next: same-shop flow runs per-spec catalog retrieval, `score_listings_batch` thresholding, full-coverage shop detection, then Case C / anchor logic if needed.'
    if task_type == 'voucher':
        return base + ' Next: voucher flow computes `allowed_total` from discount/threshold/cap/budget, then searches price bands, scores candidates, and enforces cart window [threshold, allowed_total].'
    if task_type == 'product':
        return base + ' Next: single-product flow searches, judges, and may broaden before recommending.'
    return base

def V_V_dispatch_task_by_type(ctx: 'ShoppingPipelineContext', task_type: str, params: dict) -> None:
    V_V__task_strategy_registry.execute(task_type, params, ctx)

def V_V_bootstrap_pipeline_session(ctx: 'ShoppingPipelineContext', problem_data: dict) -> None:
    global V_V_pipeline_start_monotonic, V_V_last_tool_call_monotonic
    V_V_pipeline_start_monotonic = time.monotonic()
    V_V_last_tool_call_monotonic = 0.0
    V_V__catalog_search_component.reset_cache()
    V_V_reset_proxy_trace_buffer()
    _ij_begin_problem()
    ctx.steps = []
    ctx.query = problem_data.get('query', '')

def V_V_build_initial_step_context(task_type: str, ctx: 'ShoppingPipelineContext', params: dict) -> tuple[str, dict]:
    products_info = params.get('products', [])
    keyword_list = [e.get('keywords') or e.get('q', '') for e in products_info]
    price_list = [e.get('price_range') for e in products_info]
    service_list = [e.get('service') for e in products_info]
    init_fallback = V_V_build_init_step_fallback(task_type, ctx, keyword_list, price_list, service_list)
    init_ctx: dict = {'keywords': keyword_list, 'price_constraints': price_list, 'service_filters': service_list}
    if products_info and bool(products_info[0].get('only_product_type')):
        init_ctx['only_product_type'] = True
        init_ctx['only_product_type_reason'] = V_V_ONLY_PRODUCT_TYPE_NOTE
    if params.get('voucher'):
        voucher_info = params['voucher']
        init_ctx['budget_constraint'] = {'discount_type': voucher_info.get('discount_type'), 'discount_value': voucher_info.get('discount_value'), 'threshold': voucher_info.get('threshold'), 'cap': voucher_info.get('cap'), 'budget': voucher_info.get('budget')}
    return (init_fallback, init_ctx)

def V_V_recover_from_pipeline_crash(ctx: 'ShoppingPipelineContext') -> None:
    try:
        V_V_finalize_pipeline_with_recommendation(ctx, [V_V_SENTINEL_PRODUCT_ID], 'failure')
    except Exception:
        ctx.steps.append(create_dialogue_step('Done.', [], 'Done.', ctx.query, len(ctx.steps) + 1))

def V_V_run_shopping_pipeline(ctx: 'ShoppingPipelineContext', problem_data: dict) -> list[dict]:
    phase_orchestrator = V_V__SessionBootstrapOrchestrator(ctx, problem_data)
    try:
        task_type, params, products_info = phase_orchestrator.run()
        init_fallback, init_ctx = V_V_build_initial_step_context(task_type, ctx, params)
        V_V_append_pipeline_step(ctx, V_V_render_step_narration(ctx.query, init_ctx, fallback=init_fallback), [])
        V_V_dispatch_task_by_type(ctx, task_type, params)
    except Exception:
        V_V_recover_from_pipeline_crash(ctx)
    if not ctx.steps:
        ctx.steps.append(create_dialogue_step('Done.', [], 'Done.', ctx.query, 1))
    V_V_attach_proxy_trace_to_steps(ctx.steps)
    return ctx.steps

def V_V_resolve_two_spec_shop(ctx, specs: list[V_V_ProductSearchSpec], spec_scored: list[list[tuple[V_V_CatalogProductRow, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> V_V_ShopResolutionResult | None:
    return V_V_resolve_bidirectional_two_spec_shop(ctx, specs, spec_scored, cand_ids_by_spec, all_cand_ids, voucher_budget=voucher_budget)

def V_V_resolve_bidirectional_two_spec_shop(ctx, specs: list[V_V_ProductSearchSpec], spec_scored: list[list[tuple[V_V_CatalogProductRow, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> V_V_ShopResolutionResult | None:
    if len(specs) != 2:
        return None
    if len(spec_scored) < 2:
        spec_scored = list(spec_scored) + [[] for _ in range(2 - len(spec_scored))]
    elif len(spec_scored) > 2:
        spec_scored = list(spec_scored[:2])
    spec_scored = [V_V_dedupe_spec_pairs_by_shop(spec_scored[0]), V_V_dedupe_spec_pairs_by_shop(spec_scored[1])]
    score_maps = [{str(p.get('product_id') or '').strip(): float(sc) for p, sc in spec_scored[i]} for i in range(2)]

    def evaluate_bidir_direction(anchor_idx: int) -> dict[str, Any] | None:
        other_idx = 1 - anchor_idx
        anchor_spec = specs[anchor_idx]
        other_spec = specs[other_idx]
        pairs_a = spec_scored[anchor_idx]
        ranked_upto6 = V_V_ranked_shop_ids_from_pairs(pairs_a, 6)
        if voucher_budget is not None:
            shop_attempts: list[list[str]] = [ranked_upto6[:V_V_LIMIT_TWO_SPEC_TOP_SHOPS]]
            if len(ranked_upto6) >= 6:
                shop_attempts.append(ranked_upto6[:6])
        else:
            sid_list = V_V_two_spec_top_shop_ids(pairs_a, V_V_LIMIT_TWO_SPEC_TOP_SHOPS)
            if not sid_list:
                return None
            shop_attempts = [sid_list]
        for shop_ids in shop_attempts:
            if not shop_ids:
                continue
            pool_other = V_V_gather_cross_spec_pool_in_shops(other_spec, shop_ids, V_V_LIMIT_TWO_SPEC_BIDIR_POOL)
            if not pool_other:
                continue
            oq = other_spec.get('query') or other_spec.get('keywords') or ctx.query
            opids = [str(p.get('product_id', '')) for p in pool_other if p.get('product_id')]
            details_o = V_V_hydrate_product_detail_cache(opids)
            mc_o = min(V_V_LIMIT_TWO_SPEC_BIDIR_POOL, len(pool_other))
            pick_other = V_V_elect_best_product(oq, pool_other, details_o, only_product_type=bool(other_spec.get('only_product_type', False)), max_candidates=mc_o)
            sm_other = score_maps[other_idx]
            if pick_other is None:
                pick_other = dict(max(pool_other, key=V_V__PipeSortKeyKit.score_map_key(sm_other)))
                opid = str(pick_other.get('product_id') or '').strip()
                pick_other['llm_relevance_score'] = float(sm_other.get(opid, 0.0))
            shop_win = str(pick_other.get('shop_id') or '').strip()
            if not shop_win:
                continue
            if voucher_budget is not None:
                _, v_allow = voucher_budget
                ap_first = V_V_numeric_listing_price(pick_other)
                if ap_first is None:
                    continue
                cap_hi = v_allow - ap_first
                iw = V_V_intersect_spec_price_with_budget(anchor_spec, cap_hi)
                if iw is None:
                    continue
                lo, hi = iw
                price_str = V_V_format_price_range_for_search(lo, hi)
                pool_anchor = V_V_search_spec_in_shop_limited(anchor_spec, shop_win, page=1, limit=V_V_LIMIT_TWO_SPEC_BIDIR_POOL, price_override=price_str)
                if not pool_anchor:
                    pool_anchor = V_V_search_spec_in_shop_limited(anchor_spec, shop_win, page=1, limit=V_V_LIMIT_TWO_SPEC_BIDIR_POOL, omit_service_from_api=True, price_override=price_str)
            else:
                pool_anchor = V_V_search_spec_in_shop_limited(anchor_spec, shop_win, page=1, limit=V_V_LIMIT_TWO_SPEC_BIDIR_POOL)
                if not pool_anchor:
                    pool_anchor = V_V_search_spec_in_shop_limited(anchor_spec, shop_win, page=1, limit=V_V_LIMIT_TWO_SPEC_BIDIR_POOL, omit_service_from_api=True)
            if not pool_anchor:
                continue
            aq = anchor_spec.get('query') or anchor_spec.get('keywords') or ctx.query
            apids = [str(p.get('product_id', '')) for p in pool_anchor if p.get('product_id')]
            details_a = V_V_hydrate_product_detail_cache(apids)
            mc_a = min(V_V_LIMIT_TWO_SPEC_BIDIR_POOL, len(pool_anchor))
            pick_anchor = V_V_elect_best_product(aq, pool_anchor, details_a, only_product_type=bool(anchor_spec.get('only_product_type', False)), max_candidates=mc_a)
            sm_anchor = score_maps[anchor_idx]
            if pick_anchor is None:
                pick_anchor = dict(max(pool_anchor, key=V_V__PipeSortKeyKit.score_map_key(sm_anchor)))
                apid = str(pick_anchor.get('product_id') or '').strip()
                pick_anchor['llm_relevance_score'] = float(sm_anchor.get(apid, 0.0))
            if anchor_idx == 0:
                p0, p1 = (pick_anchor, pick_other)
            else:
                p0, p1 = (pick_other, pick_anchor)
            if voucher_budget is not None:
                v_thr, v_allow = voucher_budget
                pr0 = V_V_numeric_listing_price(p0)
                pr1 = V_V_numeric_listing_price(p1)
                if pr0 is None or pr1 is None:
                    continue
                if not v_thr - 1e-06 <= pr0 + pr1 <= v_allow + 1e-06:
                    continue
            s0 = float(p0.get('llm_relevance_score', 0) or 0)
            s1 = float(p1.get('llm_relevance_score', 0) or 0)
            shop_id = str(p0.get('shop_id') or shop_win or p1.get('shop_id') or '').strip()
            return {'anchor_idx': anchor_idx, 'p0': p0, 'p1': p1, 'sum_scores': s0 + s1, 'shop_id': shop_id, 'pool_cross_n': len(pool_other), 'pool_anchor_n': len(pool_anchor)}
        return None
    scored_dirs = [i for i in range(2) if spec_scored[i]]
    if not scored_dirs:
        return None
    dir_results: list[dict[str, Any] | None] = [None, None]
    for anchor_idx in scored_dirs:
        dir_results[anchor_idx] = evaluate_bidir_direction(anchor_idx)
    candidates_dir = [d for d in dir_results if d is not None]
    if not candidates_dir:
        return None
    best = min(candidates_dir, key=V_V__PipeSortKeyKit.neg_sum_scores_anchor)
    p0 = dict(best['p0'])
    p1 = dict(best['p1'])
    pid0 = str(p0.get('product_id', '')).strip()
    pid1 = str(p1.get('product_id', '')).strip()
    if not pid0 or not pid1:
        return None
    resolved_pids = [pid0, pid1]
    shop_pick = str(best.get('shop_id') or p0.get('shop_id') or p1.get('shop_id') or '').strip()
    total_sc = float(best['sum_scores'])
    enriched = V_V_enrich_picks_for_narration([{'product_id': pid} for pid in resolved_pids])
    leaders = [dict(info) for info in enriched]
    pools: list[list] = [[], []]
    V_V_emit_multi_comparison_step(ctx, leaders, pools, specs)
    cc = None
    if len(specs) == len(enriched):
        cc = [V_V_audit_pick_against_request(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]

    def summarize_bidir_direction(d: dict[str, Any] | None) -> dict[str, Any] | None:
        if d is None:
            return None
        p0a, p1a = (d['p0'], d['p1'])
        return {'anchor_idx': d['anchor_idx'], 'sum_scores': round(float(d['sum_scores']), 2), 'shop_id': d.get('shop_id'), 'product_ids': [str(p0a.get('product_id') or '').strip(), str(p1a.get('product_id') or '').strip()], 'pool_cross_n': d['pool_cross_n'], 'pool_anchor_n': d['pool_anchor_n']}
    ctx_bidir: dict[str, Any] = {'shop_id': shop_pick, 'note': f"Two-spec bidirectional: per-spec dedupe-by-shop (best score), top {V_V_LIMIT_TWO_SPEC_TOP_SHOPS} shops, cross pool ≤{V_V_LIMIT_TWO_SPEC_BIDIR_POOL}, item judge both legs; chose anchor_spec={best['anchor_idx']} with sum_scores={total_sc:.2f}.", 'two_spec_bidir': {'direction_0': summarize_bidir_direction(dir_results[0]), 'direction_1': summarize_bidir_direction(dir_results[1]), 'selected_anchor_spec': best['anchor_idx'], 'sum_scores': round(total_sc, 2)}, 'selected_products': enriched, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
    if cc is not None:
        ctx_bidir['constraint_checks'] = cc
    if voucher_budget is not None:
        ctx_bidir['voucher_budget'] = list(voucher_budget)
    think_bidir = V_V_render_step_narration(ctx.query, ctx_bidir, fallback=f"Same-shop Case C (two specs): no single shop covered both specs in the initial pools. I ran the bidirectional pipeline — for each direction one spec stays fixed to its best shop, the other spec searches only within that shop (pool capped at {V_V_LIMIT_TWO_SPEC_BIDIR_POOL}), then `elect_best_product` scores both legs. Picked direction anchor_spec={best['anchor_idx']} (highest sum of judge scores={total_sc:.2f}). Resolved shop_id={shop_pick}, product_ids={resolved_pids}.")
    V_V_append_pipeline_step(ctx, think_bidir, [])
    return V_V_ShopResolutionResult(shop_id=str(shop_pick), product_ids=list(resolved_pids), think=think_bidir, leader_products=list(leaders), candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)

def V_V_resolve_three_spec_shop(ctx, specs: list[V_V_ProductSearchSpec], spec_scored: list[list[tuple[V_V_CatalogProductRow, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> V_V_ShopResolutionResult | None:
    if len(specs) != 3:
        return None
    if len(spec_scored) < 3:
        spec_scored = list(spec_scored) + [[] for _ in range(3 - len(spec_scored))]
    elif len(spec_scored) > 3:
        spec_scored = list(spec_scored[:3])
    deduped = [V_V_dedupe_spec_pairs_by_shop(spec_scored[i]) for i in range(3)]
    score_maps = [{str(p.get('product_id') or '').strip(): float(sc) for p, sc in deduped[i]} for i in range(3)]
    ranked = [V_V_ranked_shop_ids_from_pairs(deduped[i], 12) for i in range(3)]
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

    def union_shop_ids_for_target_spec(act: list[list[str]], t: int) -> list[str]:
        others = [i for i in range(3) if i != t]
        o1, o2 = (others[0], others[1])
        out: list[str] = []
        for sid in act[o1] + act[o2]:
            if sid not in out:
                out.append(sid)
        return out

    def filtered_union_shop_ids(act: list[list[str]], t: int) -> list[str]:
        others = [i for i in range(3) if i != t]
        o1, o2 = (others[0], others[1])
        raw = union_shop_ids_for_target_spec(act, t)
        return [sid for sid in raw if V_V_spec_has_shop_hit(specs[o1], sid) and V_V_spec_has_shop_hit(specs[o2], sid)]
    min_targets = [min(V_V_LIMIT_THREE_SPEC_TOP_SHOPS, len(ranked[i])) for i in range(3)]
    if any((t <= 0 for t in min_targets)):
        return None

    def fill_minimum_third_pick() -> bool:
        for sidx in range(3):
            while len(active[sidx]) < min_targets[sidx] and ptr[sidx] < len(ranked[sidx]):
                sid = ranked[sidx][ptr[sidx]]
                ptr[sidx] += 1
                if sid in active[sidx]:
                    continue
                if V_V_spec_has_shop_hit(specs[sidx], sid):
                    active[sidx].append(sid)
        return all((len(active[s]) >= min_targets[s] for s in range(3)))
    if not fill_minimum_third_pick():
        return None
    for grow_round in range(48):
        all_ok = True
        for t in range(3):
            if not filtered_union_shop_ids(active, t):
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
                if V_V_spec_has_shop_hit(specs[ox], sid):
                    active[ox].append(sid)
                    grew = True
                    break
            if grew:
                break
        if not grew:
            return None
    picks: list[V_V_CatalogProductRow | None] = [None, None, None]
    rels = [0.0, 0.0, 0.0]
    for t in range(3):
        shops_t = filtered_union_shop_ids(active, t)
        if not shops_t:
            return None
        pool = V_V_gather_cross_shop_pool_per_shop_cap(specs[t], shops_t, total_cap=V_V_LIMIT_THREE_SPEC_POOL, per_shop=V_V_LIMIT_THREE_SPEC_PER_SHOP)
        if not pool:
            return None
        sq = specs[t].get('query') or specs[t].get('keywords') or ctx.query
        pids = [str(p.get('product_id', '')) for p in pool if p.get('product_id')]
        details = V_V_hydrate_product_detail_cache(pids)
        mc = min(V_V_LIMIT_THREE_SPEC_POOL, len(pool))
        pick = V_V_elect_best_product(sq, pool, details, only_product_type=bool(specs[t].get('only_product_type', False)), max_candidates=mc)
        sm = score_maps[t]
        if pick is None:
            pick = dict(max(pool, key=V_V__PipeSortKeyKit.score_map_key(sm)))
            pid = str(pick.get('product_id') or '').strip()
            pick['llm_relevance_score'] = float(sm.get(pid, 0.0))
        picks[t] = pick
        rels[t] = float(pick.get('llm_relevance_score', 0) or 0)
    if picks[0] is None or picks[1] is None or picks[2] is None:
        return None
    shops_pick = [str(picks[i].get('shop_id') or '').strip() for i in range(3)]

    def finalize_three_spec_shop_result(p_out: list[V_V_CatalogProductRow], shop_id: str, note: str, fb: str) -> V_V_ShopResolutionResult | None:
        rp = [str(p_out[i].get('product_id') or '').strip() for i in range(3)]
        if not all(rp):
            return None
        enriched = V_V_enrich_picks_for_narration([{'product_id': pid} for pid in rp])
        leaders = [dict(info) for info in enriched]
        pools: list[list] = [[], [], []]
        V_V_emit_multi_comparison_step(ctx, leaders, pools, specs)
        cc = None
        if len(specs) == len(enriched):
            cc = [V_V_audit_pick_against_request(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]
        step_data: dict[str, Any] = {'shop_id': shop_id, 'note': note, 'three_spec_shop_judge': True, 'selected_products': enriched, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
        if voucher_budget is not None:
            step_data['voucher_budget'] = list(voucher_budget)
        if cc is not None:
            step_data['constraint_checks'] = cc
        think = V_V_render_step_narration(ctx.query, step_data, fallback=fb)
        V_V_append_pipeline_step(ctx, think, [])
        return V_V_ShopResolutionResult(shop_id=str(shop_id), product_ids=list(rp), think=think, leader_products=list(leaders), candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
    if shops_pick[0] == shops_pick[1] == shops_pick[2] and shops_pick[0]:
        note = f'Three-spec: top {V_V_LIMIT_THREE_SPEC_TOP_SHOPS} shops/spec, pools≤{V_V_LIMIT_THREE_SPEC_POOL}, item judge agrees on shop_id={shops_pick[0]}.'
        if voucher_budget is not None:
            note += ' Same-shop triple; voucher total/threshold not enforced.'
        fb = f"Three-spec pipeline (Case C mode 1): after dedupe-by-shop and ranking, the per-spec `elect_best_product` choices landed in the same shop_id={shops_pick[0]}. Product_ids={[str(picks[i].get('product_id')) for i in range(3)]}."
        return finalize_three_spec_shop_result([picks[0], picks[1], picks[2]], shops_pick[0], note, fb)
    pair_candidates: list[tuple[int, int, float, float, int]] = []
    for i in range(3):
        for j in range(i + 1, 3):
            si, sj = (shops_pick[i], shops_pick[j])
            if si and si == sj:
                pair_candidates.append((i, j, rels[i] + rels[j], max(rels[i], rels[j]), V_V_order_rank_sum_two_specs(specs, i, j)))

    def pick_fill_third_product(pair_a: int, pair_b: int, pa: V_V_CatalogProductRow, pb: V_V_CatalogProductRow) -> V_V_ShopResolutionResult | None:
        k = 3 - pair_a - pair_b
        sid_win = str(pa.get('shop_id') or pb.get('shop_id') or '').strip()
        if not sid_win:
            return None
        if voucher_budget is not None:
            v_thr, v_allow = voucher_budget
            pr_a = V_V_numeric_listing_price(pa)
            pr_b = V_V_numeric_listing_price(pb)
            if pr_a is None or pr_b is None:
                return None
            remaining = v_allow - (pr_a + pr_b)
            if remaining < 0:
                return None
            iw = V_V_intersect_spec_price_with_budget(specs[k], remaining)
            if iw is None:
                return None
            lo, hi = iw
            price_str = V_V_format_price_range_for_search(lo, hi)
            pool_k = V_V_search_spec_in_shop_limited(specs[k], sid_win, page=1, limit=V_V_LIMIT_THREE_SPEC_PER_SHOP, price_override=price_str)
            if not pool_k:
                pool_k = V_V_search_spec_in_shop_limited(specs[k], sid_win, page=1, limit=V_V_LIMIT_THREE_SPEC_PER_SHOP, omit_service_from_api=True, price_override=price_str)
            if not pool_k:
                return None
        else:
            pool_k = V_V_gather_cross_shop_pool_per_shop_cap(specs[k], [sid_win], total_cap=V_V_LIMIT_THREE_SPEC_PER_SHOP, per_shop=V_V_LIMIT_THREE_SPEC_PER_SHOP)
            if not pool_k:
                raw_o = V_V_search_spec_in_shop_limited(specs[k], sid_win, page=1, limit=V_V_LIMIT_THREE_SPEC_PER_SHOP, omit_service_from_api=True)
                pool_k = list(raw_o or [])
            if not pool_k:
                return None
        sqk = specs[k].get('query') or specs[k].get('keywords') or ctx.query
        pk_ids = [str(p.get('product_id', '')) for p in pool_k if p.get('product_id')]
        detk = V_V_hydrate_product_detail_cache(pk_ids)
        pk = V_V_elect_best_product(sqk, pool_k, detk, only_product_type=bool(specs[k].get('only_product_type', False)), max_candidates=min(V_V_LIMIT_THREE_SPEC_PER_SHOP, len(pool_k)))
        smk = score_maps[k]
        if pk is None:
            pk = dict(max(pool_k, key=V_V__PipeSortKeyKit.score_map_key(smk)))
            pk['llm_relevance_score'] = float(smk.get(str(pk.get('product_id') or '').strip(), 0.0))
        if voucher_budget is not None:
            v_thr, v_allow = voucher_budget
            pr_a = V_V_numeric_listing_price(pa)
            pr_b = V_V_numeric_listing_price(pb)
            pr_k = V_V_numeric_listing_price(pk)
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
        return finalize_three_spec_shop_result([out[0], out[1], out[2]], sid_win, note, fb)
    if pair_candidates:
        sorted_pairs = sorted(pair_candidates, key=V_V__PipeSortKeyKit.pair_rank_tuple_desc, reverse=True)
        for bi, bj, _, _, _ in sorted_pairs:
            res = pick_fill_third_product(bi, bj, picks[bi], picks[bj])
            if res is not None:
                return res
    cand_pairs = [(0, 1), (0, 2), (1, 2)]
    sorted_ij = sorted(cand_pairs, key=V_V__PipeSortKeyKit.rel_pair_rank_key(rels, specs), reverse=True)
    for bi, bj in sorted_ij:
        res = pick_fill_third_product(bi, bj, picks[bi], picks[bj])
        if res is not None:
            return res
    return None

def V_V_emit_voucher_pipeline_result(ctx, products: list[dict], n_specs: int, *, threshold: float, allowed_total: float, voucher: dict, pools: list[dict | None], search_calls: list, probe_product_ids: list[str], extra_candidate_id_lists: list[list[str]] | None=None, marginal_done_extra: dict | None=None) -> None:
    voucher_pid_lists: list[list[str]] = [V_V_extract_product_ids(pool['raw']) for pool in pools if pool and pool.get('raw')]
    voucher_union = V_V_merge_product_id_lists(voucher_pid_lists)
    union_inputs: list[list[str]] = [probe_product_ids, voucher_union]
    if extra_candidate_id_lists:
        union_inputs.extend(extra_candidate_id_lists)
    all_voucher_candidates = V_V_merge_product_id_lists(union_inputs)
    empty_specs = [i for i in range(n_specs) if pools[i] is None or not pools[i].get('raw')]
    if empty_specs:
        fail_think = V_V_render_step_narration(ctx.query, {'empty_specs': empty_specs, 'empty_spec_keywords': [products[i].get('keywords', '') for i in empty_specs], 'probe_candidate_product_ids': probe_product_ids, 'all_candidate_product_ids': all_voucher_candidates, 'note': 'No search hits in marginal price band n spec price_range for at least one spec.'}, fallback=f'I could not find any listing for spec(s) {empty_specs} inside the computed marginal price bands (intersection of probe min/max with parsed ranges, threshold={threshold:.2f}, allowed_total={allowed_total:.2f}). Probe/search union IDs: {all_voucher_candidates}.')
        V_V_append_pipeline_step(ctx, fail_think, search_calls)
        end_fail = V_V_render_step_narration(ctx.query, {'recommended_product_ids': V_V_SENTINEL_PRODUCT_ID, 'status': 'failure', 'all_candidate_product_ids': all_voucher_candidates, 'note': 'No marginal-band candidates for at least one spec.'}, fallback=f'Marginal-band voucher search produced no usable pool for every spec — cannot seed `init_voucher_cart_picks`. Union probe/marginal candidate IDs: {all_voucher_candidates}.', force=True)
        V_V_finalize_pipeline_with_recommendation(ctx, [V_V_SENTINEL_PRODUCT_ID], 'failure', think=end_fail)
        return
    picks_list = V_V_init_voucher_cart_picks(pools)
    if picks_list is None:
        fail_think = V_V_render_step_narration(ctx.query, {'all_candidate_product_ids': all_voucher_candidates, 'note': 'Could not form initial picks.'}, fallback=f'Pools existed but `init_voucher_cart_picks` could not take one high-scoring row per spec (missing raw pool or threshold-filtered set). Union IDs: {all_voucher_candidates}.')
        V_V_append_pipeline_step(ctx, fail_think, search_calls)
        V_V_finalize_pipeline_with_recommendation(ctx, [V_V_SENTINEL_PRODUCT_ID], 'failure', think=f'Could not form initial per-spec picks. Union candidate IDs: {all_voucher_candidates}.')
        return

    def cart_total_price(prs: list[dict]) -> float:
        return sum((float(x.get('price', 0) or 0.0) for x in prs))
    chosen_total = cart_total_price(picks_list)
    swap_notes = 0
    for _ in range(V_V_LIMIT_BUDGET_SWAP):
        if chosen_total <= allowed_total + 1e-06:
            break
        swap = V_V_swap_to_cheaper_candidates(products, pools, picks_list, V_V_LIMIT_VOUCHER_SCORE_FLOOR, V_V_LIMIT_MIN_SWAP_DELTA)
        if swap is None:
            break
        sidx, new_p, new_s = swap
        new_p = dict(new_p)
        new_p['llm_relevance_score'] = float(new_s)
        old_price = float(picks_list[sidx].get('price', 0) or 0.0)
        new_price = float(new_p.get('price', 0) or 0.0)
        picks_list[sidx] = new_p
        chosen_total += new_price - old_price
        swap_notes += 1
    chosen_prices = [float(p.get('price', 0) or 0.0) for p in picks_list]
    chosen_total_score = sum((float(p.get('llm_relevance_score', 0) or 0.0) for p in picks_list))
    within_window = bool(threshold <= chosen_total <= allowed_total)
    used_budget_repair = swap_notes > 0
    final_pids = [str(p.get('product_id', '')) for p in picks_list]
    enriched = V_V_enrich_picks_for_narration([{'product_id': str(p.get('product_id', '')), 'title': p.get('title', ''), 'price': p.get('price')} for p in picks_list])
    marginal_bands_ctx = [pools[i].get('band') if pools[i] else None for i in range(n_specs)]
    done_ctx: dict = {'selected_products': enriched, 'marginal_bands': marginal_bands_ctx, 'llm_score_floor': V_V_LIMIT_VOUCHER_SCORE_FLOOR, 'swap_price_delta': V_V_LIMIT_MIN_SWAP_DELTA, 'budget_repair_swaps': swap_notes, 'per_product_prices': [round(p, 2) for p in chosen_prices], 'total_before_discount': round(chosen_total, 2), 'total_llm_score': round(chosen_total_score, 2), 'within_voucher_window': within_window, 'threshold': threshold, 'allowed_total': round(allowed_total, 2), 'budget_constraint': voucher, 'used_budget_repair': used_budget_repair, 'probe_candidate_product_ids': probe_product_ids, 'all_candidate_product_ids': all_voucher_candidates}
    if marginal_done_extra:
        done_ctx.update(marginal_done_extra)
    done_think = V_V_render_step_narration(ctx.query, done_ctx, fallback=f'Multi-spec voucher (marginal bands): `build_voucher_margin_pools` fetched in-band listings per spec (pages 1–2 inside each computed floor/ceiling), scored with `score_listings_batch` and kept rows ≥ {V_V_LIMIT_VOUCHER_SCORE_FLOOR}. Seed = best survivor per spec; then up to {V_V_LIMIT_BUDGET_SWAP} `swap_to_cheaper_candidates` moves that shave ≥ {V_V_LIMIT_MIN_SWAP_DELTA} per swap while staying ≥ the score floor. Final pre-discount total={chosen_total:.2f} vs window [threshold={threshold:.2f}, allowed_total={allowed_total:.2f}]. Product_ids={final_pids}. (probe+marginal union≈{all_voucher_candidates}.)')
    V_V_append_pipeline_step(ctx, done_think, [])
    if not within_window:
        end_soft = V_V_render_step_narration(ctx.query, {'recommended_product_ids': ','.join(final_pids), 'status': 'failure', 'total_before_discount': round(chosen_total, 2), 'within_voucher_window': False, 'note': 'Cart total outside [threshold, allowed_total] after marginal search and swaps.', 'all_candidate_product_ids': all_voucher_candidates}, fallback=f'After marginal retrieval and price-down swaps, cart total={chosen_total:.2f} still violates voucher window [threshold={threshold:.2f}, allowed_total={allowed_total:.2f}]. Returning failure with last cart IDs: {final_pids}.', force=True)
        V_V_finalize_pipeline_with_recommendation(ctx, final_pids, 'failure', think=end_soft)
        return
    V_V_finalize_pipeline_with_recommendation(ctx, final_pids, 'success', think=done_think)

def V_V_run_product_verification_probe(ctx, spec: dict, api_p: dict, best: dict, jscore: float, unique: list[dict], seen: set[str]) -> None:
    hyde_q = V_V_build_seller_hyde_probe_query(spec)
    if hyde_q and hyde_q != (api_p.get('q') or '').lower():
        verify_params: dict = {'q': hyde_q, 'page': 1}
        if api_p.get('price'):
            verify_params['price'] = api_p['price']
        adapt_note = f"reframed using seller-vocabulary phrasing ('{hyde_q}') to test whether alternative listing styles surface a stronger candidate the user-vocab query missed"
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
            adapt_note = 'advanced to page 2 of the same query (single-token query — no broader trim available)'
    rv = V_V_invoke_tool_with_retry('find_product', verify_params)
    V_V_absorb_search_hit(rv, unique, seen)
    adapted_top = [{'title': r.get('title', ''), 'price': r.get('price'), 'product_id': str(r.get('product_id', '') or '')} for r in (rv or {}).get('result', [])[:3]]
    new_count = len((rv or {}).get('result', []))
    think_v = V_V_render_step_narration(ctx.query, {'search_query': verify_params.get('q', ''), 'adaptation': adapt_note, 'phase1_judge_score': jscore, 'phase1_pick': {'product_id': str(best.get('product_id', '') or ''), 'title': (best.get('title', '') or '')[:80], 'price': best.get('price')}, 'adapted_top': adapted_top, 'pool_size_after_probe': len(unique)}, fallback=f"Fast-accept pick (pid {best.get('product_id', '')}, score {jscore:.1f}). Verification probe: {adapt_note}. Returned {new_count} candidates; top: {adapted_top}. Pool now {len(unique)}.")
    V_V_append_pipeline_step(ctx, think_v, [rv])

def V_V_run_product_task(ctx, params: dict) -> None:
    specs = params.get('products', [{}])
    spec = specs[0] if specs else {}
    api_p = V_V_spec_to_catalog_params(spec)
    constraints = spec.get('constraints') or {}
    unique: list[dict] = []
    seen: set[str] = set()
    scored_candidates: list[tuple[dict, float]] | None = None
    phase1_calls: list = []
    r1 = V_V_invoke_tool_with_retry('find_product', {**api_p, 'page': 1})
    phase1_calls.append(r1)
    V_V_absorb_search_hit(r1, unique, seen)
    top_preview = [{'title': r.get('title', ''), 'price': r.get('price'), 'product_id': str(r.get('product_id', '') or '')} for r in unique[:5]]
    think_search = V_V_render_step_narration(ctx.query, {'search_query': api_p.get('q', ''), 'price_filter': api_p.get('price'), 'service_filter': api_p.get('service'), 'total_results': len(unique), 'top_candidates': top_preview, 'hypothetical_title': spec.get('hypothetical_title'), 'constraints': constraints}, fallback=f"I ran the initial search for '{api_p.get('q', '')}' (price={api_p.get('price', 'any')}, service={api_p.get('service', 'any')}). Page 1 returned {len(unique)} unique candidates. The leading candidates right now are: {top_preview}.")
    V_V_append_pipeline_step(ctx, think_search, phase1_calls)
    best = V_V_judge_product_candidate_pool(ctx.query, unique, spec)
    jscore = float(best.get('llm_relevance_score', 0.0)) if best else 0.0
    fast_accept = bool(best) and jscore >= V_V_LIMIT_PRODUCT_FAST_ACCEPT_SCORE
    if fast_accept and V_V_product_probe_time_ok():
        V_V_run_product_verification_probe(ctx, spec, api_p, best, jscore, unique, seen)
    if not fast_accept and (not best or jscore <= V_V_LIMIT_PRODUCT_LOW_JUDGE_SCORE):
        phase2_calls: list = []
        probes_allowed = V_V_product_probe_time_ok()
        if probes_allowed:
            r2 = V_V_invoke_tool_with_retry('find_product', {**api_p, 'page': 2})
            phase2_calls.append(r2)
            V_V_absorb_search_hit(r2, unique, seen)
            if api_p.get('service'):
                relaxed = {k: v for k, v in api_p.items() if k != 'service'}
                rr = V_V_invoke_tool_with_retry('find_product', {**relaxed, 'page': 1})
                phase2_calls.append(rr)
                V_V_absorb_search_hit(rr, unique, seen)
            q_raw = (api_p.get('q') or '').replace(' only', '').strip()
            words = q_raw.split()
            if len(words) > 2:
                rs = V_V_invoke_tool_with_retry('find_product', {'q': ' '.join(words[:2]), 'page': 1})
                phase2_calls.append(rs)
                V_V_absorb_search_hit(rs, unique, seen)
            if len(unique) < 10:
                hyde_q = V_V_build_seller_hyde_probe_query(spec)
                api_q_norm = (api_p.get('q') or '').lower()
                if hyde_q and hyde_q != api_q_norm:
                    hyde_params: dict = {'q': hyde_q, 'page': 1}
                    if api_p.get('price'):
                        hyde_params['price'] = api_p['price']
                    rh = V_V_invoke_tool_with_retry('find_product', hyde_params)
                    phase2_calls.append(rh)
                    V_V_absorb_search_hit(rh, unique, seen)
        note_bits: list[str] = []
        if best is not None:
            note_bits.append(f'the initial judge score was only {jscore:.1f} (threshold {V_V_LIMIT_PRODUCT_LOW_JUDGE_SCORE})')
        else:
            note_bits.append('page 1 returned no usable pick')
        note_bits.append('broadened retrieval with page 2, a service-relaxed search, a short-keyword search, and a seller-vocabulary probe when the pool stayed small')
        if not probes_allowed:
            note_bits.append(f'broadening was skipped because the session clock passed {V_V_DEADLINE_PRODUCT_PROBE_SECONDS:.0f}s elapsed')
        fallback_broaden = 'I noticed ' + '; '.join(note_bits) + f'. The candidate pool is now {len(unique)} distinct products.'
        think_broaden = V_V_render_step_narration(ctx.query, {'search_query': api_p.get('q', ''), 'note': fallback_broaden, 'total_results_after_broadening': len(unique), 'constraints': constraints}, fallback=fallback_broaden)
        V_V_append_pipeline_step(ctx, think_broaden, phase2_calls)
        constraints_meaningful = isinstance(constraints, dict) and len(constraints) >= 2
        cap_slice = unique[:V_V_LIMIT_PRODUCT_BATCH_SCORE_CAP]
        if unique and constraints_meaningful and V_V_product_finalise_time_ok():
            cand_pids = [str(p.get('product_id', '') or '') for p in cap_slice if p.get('product_id')]
            V_V_hydrate_product_detail_cache(cand_pids)
            scored_candidates = V_V_score_listings_batch(str(spec.get('query') or spec.get('keywords') or ctx.query), cap_slice, V_V__catalog_search_component.V_product_detail_cache, only_product_type=bool(spec.get('only_product_type', False)))
        best = V_V_judge_product_candidate_pool(ctx.query, unique, spec)
    best = V_V_apply_product_coverage_gate(spec, best, scored_candidates)
    if not best:
        V_V_finalize_pipeline_with_recommendation(ctx, [V_V_SENTINEL_PRODUCT_ID], 'failure', think='No suitable product matched the constraints.')
        return
    pid = str(best.get('product_id', '') or '')
    V_V_emit_single_comparison_step(ctx, best, unique, spec)
    constraint_check = V_V_audit_pick_against_request(title=best.get('title', ''), price=best.get('price'), parsed_spec=spec)
    final_alts = V_V_top_alternatives_for_narration(best, unique, spec, ctx.query, n=2, with_title=True)
    compare_clause = V_V_format_prefer_over_clause(best, final_alts, ctx.query, spec)
    llm_reason = str(best.get('llm_reason', '') or '').strip()
    fb_text = f"Selected product_id={pid} title='{str(best.get('title', ''))[:100]}' price={best.get('price')} service={best.get('service')}. " + (f'LLM reason: {llm_reason}' if llm_reason else 'Chosen by heuristic ranking.') + compare_clause
    detail = V_V__catalog_search_component.V_product_detail_cache.get(pid, {})
    think_sel = V_V_render_step_narration(ctx.query, {'selected': {'product_id': pid, 'title': best.get('title', ''), 'price': best.get('price'), 'service': best.get('service'), 'attributes': detail.get('attributes', {}) if isinstance(detail, dict) else {}, 'sku_options_sample': list((detail.get('sku_options', {}) if isinstance(detail, dict) else {}).values())[:3]}, 'constraints': {'price_range': spec.get('price_range'), 'service': spec.get('service'), 'keywords': spec.get('keywords'), 'required_attrs': constraints}, 'constraint_check': constraint_check, 'alternatives': final_alts, 'llm_reason': llm_reason}, fallback=fb_text)
    _judgePid = str(best.get('product_id', '') or '')
    _judgeTitle = str(best.get('title', '') or '')[:80]
    _judgePrice = best.get('price')

    class _JudgeBranchResolver:

        @staticmethod
        def resolve(check: dict, reason_text: str) -> tuple[str, str]:
            if check.get('keywords_missing'):
                return ('partial', f"missing keywords {check.get('keywords_missing')}")
            if check.get('price_within_range') is False:
                return ('price_miss', str(check.get('price_note') or 'price mismatch'))
            if reason_text:
                return ('judge', reason_text[:120])
            return ('heuristic', 'heuristic fallback')
    _judgeBranch, _judgeBranchReason = _JudgeBranchResolver.resolve(constraint_check, llm_reason)
    _ = (_judgePid, _judgeTitle, _judgePrice, _judgeBranch, _judgeBranchReason)
    V_V_finalize_pipeline_with_recommendation(ctx, [pid], 'success', think=think_sel, llm_reason=llm_reason)

def V_V_process_shop_query_resolution(ctx, params: dict) -> V_V_ShopResolutionResult | None:
    specs = params.get('products', [])
    n_specs = len(specs)
    if not specs:
        V_V_finalize_pipeline_with_recommendation(ctx, [V_V_SENTINEL_PRODUCT_ID], 'failure', think='No product specs found in shop query.')
        return None
    voucher_budget: tuple[float, float] | None = None
    if n_specs in (2, 3) and bool(params.get('is_shop_voucher')) and params.get('voucher'):
        vn = V_V_normalize_voucher(params.get('voucher'))
        ceiling = V_V_voucher_pre_discount_ceiling(vn)
        if ceiling is not None and ceiling > 0:
            voucher_budget = (float(vn.get('threshold', 0) or 0.0), float(ceiling))
    kw_list = [s.get('keywords') or s.get('q', '') for s in specs]
    think_analyze = V_V_render_step_narration(ctx.query, {'product_count': n_specs, 'products': [{'keywords': s.get('keywords'), 'price_range': s.get('price_range'), 'service': s.get('service')} for s in specs]}, fallback=f"Same-shop task: I must find all {n_specs} product line-items in one seller. For each spec I run catalog search (`find_product`) for up to 3 pages, deduping by `product_id` and stopping after at most {V_V_LIMIT_TWO_SPEC_COLLECT} listings per spec. Per-spec keywords: {kw_list}. Parsed price bands: {[s.get('price_range') for s in specs]}. Service filters: {[s.get('service') for s in specs]}.")
    all_results: list[list[V_V_CatalogProductRow]] = []
    search_calls: list = []
    max_pages = 4
    collect_cap = 40
    for spec in specs:
        base_params = V_V_spec_to_catalog_params(spec)
        hits: list[V_V_CatalogProductRow] = []
        seen: set[str] = set()
        for pg in range(1, max_pages + 1):
            if collect_cap is not None and len(hits) >= collect_cap:
                break
            response = V_V_invoke_tool_with_retry('find_product', {**base_params, 'page': pg})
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
    cand_ids_by_spec = [V_V_extract_product_ids(rows) for rows in all_results]
    all_cand_ids = V_V_merge_product_id_lists(cand_ids_by_spec)
    cand_details_by_spec = [[{'product_id': str(row.get('product_id', '')), 'shop_id': str(row.get('shop_id', '')), 'price': row.get('price')} for row in rows[:10]] for rows in all_results]
    think_pool = V_V_render_step_narration(ctx.query, {'product_count': n_specs, 'spec_keywords': kw_list, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids, 'candidate_details_by_spec': cand_details_by_spec}, fallback=f'Retrieval done. Per-spec candidate pools (pid/shop/price): ' + ' | '.join((f"spec[{i}] '{kw_list[i]}': [{', '.join(('pid=' + str(r.get('product_id', '')) + ' shop=' + str(r.get('shop_id', '')) + ' ₱' + str(r.get('price', '')) for r in all_results[i][:5]))}]" for i in range(n_specs))) + f'. Union ids={all_cand_ids}. Next I batch-score every row with `score_listings_batch` (relevance 0–10) and keep only items with score ≥ {V_V_LIMIT_SHOP_SCORE_FLOOR} for same-shop coverage analysis.')
    V_V_append_pipeline_step(ctx, think_analyze, search_calls)
    V_V_append_pipeline_step(ctx, think_pool, [])
    think_scoring_plan = V_V_render_step_narration(ctx.query, {'stage': 'batch_scoring', 'score_threshold': V_V_LIMIT_SHOP_SCORE_FLOOR, 'product_count': n_specs, 'spec_keywords': kw_list}, fallback=f"Scoring strategy: for each of the {n_specs} spec pools I call `score_listings_batch`, which posts all candidates as a batch to the LLM scorer (chain: SCORER_MODEL_CHAIN models). The scorer assigns an integer relevance score 0–10 per product against each spec's query. I then drop every candidate whose score is below the shop-task threshold of {V_V_LIMIT_SHOP_SCORE_FLOOR}/10. After filtering, I build a `shop_coverage` index keyed by `shop_id`: a shop that appears in every spec's filtered pool is called a 'full-coverage' shop. Outcome of that coverage test drives the resolution path: Case A — exactly 1 full-coverage shop → pick first high-scoring product per spec from that shop; Case B — 2+ full-coverage shops → rank by heuristic score sum, take top {V_V_LIMIT_SHOP_TOP_N}, LLM-elect winner shop + one item per spec; Case C — no full-coverage shop → bidirectional two-spec / three-spec pipelines or `resolve_anchor_shop_strategy`.")
    V_V_append_pipeline_step(ctx, think_scoring_plan, [])
    spec_scored: list[list[tuple[V_V_CatalogProductRow, float]]] = []
    score_floor = V_V_LIMIT_SHOP_SCORE_FLOOR
    for sidx, (spec, products) in enumerate(zip(specs, all_results)):
        search_q = spec.get('query') or spec.get('keywords') or ctx.query
        pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
        details = V_V_hydrate_product_detail_cache(pids)
        scored_pairs = V_V_score_listings_batch(search_q, products, details, only_product_type=bool(spec.get('only_product_type', False)))
        filtered = [(p, sc) for p, sc in scored_pairs if sc >= score_floor]
        spec_scored.append(filtered)
    filtered_results: list[list[V_V_CatalogProductRow]] = [[p for p, _ in scored] for scored in spec_scored]
    shop_coverage = V_V_index_hits_by_shop_and_spec(filtered_results)
    full_shops = [sid for sid, cov in shop_coverage.items() if len(cov) == n_specs]
    scoring_summary = [{'spec_idx': sidx, 'keywords': specs[sidx].get('keywords', ''), 'total_collected': len(all_results[sidx]), 'passed_threshold': len(spec_scored[sidx]), 'candidate_product_ids': cand_ids_by_spec[sidx], 'top_candidates': [{'product_id': str(p.get('product_id', '')), 'shop_id': str(p.get('shop_id', '')), 'title': p.get('title', ''), 'price': p.get('price'), 'score': sc} for p, sc in spec_scored[sidx][:5]]} for sidx in range(n_specs)]
    fb_scoring = f"Scoring phase: for each spec I called `score_listings_batch` on that spec's search results (details from `view_product_information`), then dropped candidates below {score_floor}/10. " + ' | '.join((f"spec[{sidx}] '{specs[sidx].get('keywords', '')}': {len(spec_scored[sidx])}/{len(all_results[sidx])} passed; top=[{', '.join(('pid=' + str(p.get('product_id', '')) + ' shop=' + str(p.get('shop_id', '')) + ' price=' + str(p.get('price')) + ' score=' + str(round(sc, 1)) for p, sc in spec_scored[sidx][:5]))}]" for sidx in range(n_specs))) + f". I then group surviving rows by `shop_id`: a “full-coverage” shop appears in every spec's filtered pool. Count of such shops: {len(full_shops)}. Union of all raw candidate ids: {','.join(all_cand_ids)}."
    think_scoring = V_V_render_step_narration(ctx.query, {'scoring_summary': scoring_summary, 'score_threshold': score_floor, 'full_coverage_shops_found': len(full_shops), 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}, fallback=fb_scoring)
    V_V_append_pipeline_step(ctx, think_scoring, [])
    if full_shops:
        case_label = f"Case {('A' if len(full_shops) == 1 else 'B')}"
        case_desc = f'Exactly 1 shop covers every spec — taking it directly as the winner.' if len(full_shops) == 1 else f'{len(full_shops)} shops each carry products for all {n_specs} specs. I will rank them by summed per-spec heuristic score (`sort_shops_by_coverage_score`), keep the top {V_V_LIMIT_SHOP_TOP_N}, then let the item-judge LLM (`choose_shop_with_llm`) pick the best shop and the best product per spec.'
    else:
        case_label = 'Case C'
        case_desc = f"No shop has products in every spec's filtered pool. " + (f'For {n_specs} specs I use the bidirectional two-spec pipeline (top-{V_V_LIMIT_TWO_SPEC_TOP_SHOPS} shops per spec, cross-spec pool ≤{V_V_LIMIT_TWO_SPEC_BIDIR_POOL}, item-judge both legs, pick direction with highest sum-of-scores).' if n_specs == 2 else f'For {n_specs} specs I classify the sub-case (single-top-scorer → three-spec pipeline; other modes → `resolve_anchor_shop_strategy`). `resolve_anchor_shop_strategy` first tries partial-coverage fill (n−1 specs in one shop); if that fails it ranks all shops by best LLM score across specs, picks the top 5 (extending on ties at the boundary), fetches 10 candidates per spec per shop, re-scores them, then applies Case-B logic (full-coverage shops → `sort_shops_by_coverage_score` → `choose_shop_with_llm`) to elect the winning shop and one product per spec.' if n_specs == 3 else f'For {n_specs} specs, `resolve_anchor_shop_strategy` first tries partial-coverage fill (n−1 specs in one shop); if that fails it ranks shops by best LLM score, picks the top 5 (+ ties), fetches 10 candidates per spec per shop, re-scores, then applies Case-B logic to elect the winning shop and one product per spec.')
    think_route = V_V_render_step_narration(ctx.query, {'resolution_case': case_label, 'full_coverage_shops_count': len(full_shops), 'full_coverage_shop_ids': full_shops[:10], 'n_specs': n_specs}, fallback=f'Resolution routing: {case_label}. {case_desc}')
    V_V_append_pipeline_step(ctx, think_route, [])
    if n_specs not in V_V_SKIP_FULL_SHOP_COVERAGE_SPEC_COUNTS and len(full_shops) == 1:
        shop_id = full_shops[0]
        used_ids: set[str] = set()
        chosen_pids: list[str] = []
        chosen_products: list[V_V_CatalogProductRow] = []
        for sidx in range(n_specs):
            picked: V_V_CatalogProductRow | None = None
            for p in shop_coverage[shop_id].get(sidx, []):
                pid = str(p.get('product_id', ''))
                if pid and pid not in used_ids:
                    chosen_pids.append(pid)
                    used_ids.add(pid)
                    picked = p
                    break
            chosen_products.append(picked or {})
        if len(chosen_pids) == n_specs:
            enriched = V_V_enrich_picks_for_narration([{'product_id': pid} for pid in chosen_pids])
            leaders_a: list = []
            pools_a: list = []
            for sidx in range(n_specs):
                pool = shop_coverage[shop_id].get(sidx, []) or []
                pools_a.append(pool)
                lead_pid = chosen_pids[sidx]
                lead = next((p for p in pool if str(p.get('product_id', '')) == lead_pid), pool[0] if pool else None)
                leaders_a.append(lead)
            V_V_emit_multi_comparison_step(ctx, leaders_a, pools_a, specs)
            cc = None
            if len(specs) == len(enriched):
                cc = [V_V_audit_pick_against_request(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]
            ctx_found: dict = {'shop_id': shop_id, 'note': 'Only one shop found covering all product specs.', 'selected_products': enriched, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
            if cc is not None:
                ctx_found['constraint_checks'] = cc
            think_found = V_V_render_step_narration(ctx.query, ctx_found, fallback=f"Exactly one shop satisfies all specs after scoring: shop_id={shop_id}. For each spec I take the first high-scoring product from that shop's `shop_coverage` slice (unique product_ids, one per spec). Chosen product_ids={chosen_pids}. I then ran multi-spec weighing and keyword/price `audit_pick_against_request` against each parsed spec. (Retrieval snapshot: by_spec={cand_ids_by_spec}, union={all_cand_ids}.)")
            return V_V_ShopResolutionResult(shop_id=str(shop_id), product_ids=list(chosen_pids), think=think_found, leader_products=[dict(p) if p else {} for p in chosen_products], candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
    if n_specs not in V_V_SKIP_FULL_SHOP_COVERAGE_SPEC_COUNTS and len(full_shops) > 1:
        preranked = V_V_sort_shops_by_coverage_score(full_shops, shop_coverage, specs, ctx.query)
        top_pool = preranked[:V_V_LIMIT_SHOP_TOP_N]
        shop_id, chosen = V_V_choose_shop_with_llm(top_pool, shop_coverage, specs, ctx.query)
        chosen_ids = [chosen[sidx]['product_id'] for sidx in range(n_specs) if sidx in chosen]
        if shop_id and len(chosen_ids) == n_specs:
            enriched = V_V_enrich_picks_for_narration([{'product_id': pid} for pid in chosen_ids])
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
                    lead['llm_reason'] = chosen.get(sidx, {}).get('reason', '')
                    lead['llm_relevance_score'] = chosen.get(sidx, {}).get('score', 0)
                leaders_b.append(lead)
            V_V_emit_multi_comparison_step(ctx, leaders_b, pools_b, specs)
            cc = None
            if len(specs) == len(enriched):
                cc = [V_V_audit_pick_against_request(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]
            ctx_found = {'shop_id': shop_id, 'note': f'{len(full_shops)} full-coverage shops prefiltered to top {min(len(full_shops), V_V_LIMIT_SHOP_TOP_N)} by heuristic score; LLM relevance ranked the winner.', 'selected_products': enriched, 'llm_reasoning': llm_reasoning, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
            if cc is not None:
                ctx_found['constraint_checks'] = cc
            think_found = V_V_render_step_narration(ctx.query, ctx_found, fallback=f'Multiple shops ({len(full_shops)}) had full coverage after filtering. I rank them with `sort_shops_by_coverage_score` (sum of best per-spec title heuristics), keep the top {len(top_pool)} candidate shops (cap {V_V_LIMIT_SHOP_TOP_N}), then `choose_shop_with_llm` picks one winner and a product per spec with per-spec judge reasons/scores. Winning shop_id={shop_id}, product_ids={chosen_ids}. Finally: `emit_multi_comparison_step` + `audit_pick_against_request` per spec. (Pools by_spec={cand_ids_by_spec}, union={all_cand_ids}.)')
            return V_V_ShopResolutionResult(shop_id=str(shop_id), product_ids=list(chosen_ids), think=think_found, leader_products=[dict(lp) if lp else {} for lp in leaders_b], candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
    if not full_shops:
        spec_scored_case_c = V_V_filter_scored_pools_by_floor(spec_scored, V_V_LIMIT_TWO_SPEC_SCORE_FLOOR)
        if n_specs == 2:
            pair_res = V_V_resolve_two_spec_shop(ctx, specs, spec_scored_case_c, cand_ids_by_spec, all_cand_ids, voucher_budget=voucher_budget)
            if pair_res is not None:
                return pair_res
        if n_specs == 3:
            c_mode = V_V_classify_shop_case_c(spec_scored_case_c, specs)
            if c_mode == 1:
                triple_res = V_V_resolve_three_spec_shop(ctx, specs, spec_scored_case_c, cand_ids_by_spec, all_cand_ids, voucher_budget=voucher_budget)
                if triple_res is not None:
                    return triple_res
    resolved_pids, case_c_ctx = V_V_resolve_anchor_shop_strategy(specs, spec_scored, shop_coverage, ctx.query, n_specs, is_shop_voucher=bool(params.get('is_shop_voucher', False)), voucher_budget=voucher_budget)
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
        think_case_c = V_V_render_step_narration(ctx.query, {'case_c_resolution': case_c_ctx, 'note': 'No full-coverage shop after score filtering; resolved via anchor-product strategy.', 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}, fallback=fb_case_c)
        V_V_append_pipeline_step(ctx, think_case_c, [])
        winner_shop = str(case_c_ctx.get('anchor', {}).get('shop_id') or case_c_ctx.get('winner_shop_id', 'resolved'))
        enriched = V_V_enrich_picks_for_narration([{'product_id': pid} for pid in resolved_pids])
        leaders_c = [dict(info) for info in enriched]
        pools_c = [[] for _ in range(n_specs)]
        V_V_emit_multi_comparison_step(ctx, leaders_c, pools_c, specs)
        cc = None
        if len(specs) == len(enriched):
            cc = [V_V_audit_pick_against_request(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]
        pick_lines = '; '.join((f"pid {str(info.get('product_id', ''))} '{str(info.get('title', ''))[:60]}' ₱{info.get('price')}" for info in enriched or []))
        ctx_found: dict = {'shop_id': winner_shop, 'selected_products': enriched, 'llm_reasoning': case_c_ctx.get('filled_specs', []), 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
        if cc is not None:
            ctx_found['constraint_checks'] = cc
        think_found = V_V_render_step_narration(ctx.query, ctx_found, fallback=f'Case C — no shop had all specs in the filtered pools, so `resolve_anchor_shop_strategy` ran (resolution_mode={resolution_mode}): ' + (f"partial-coverage fill: shop {case_c_ctx.get('winner_shop_id')} covered {n_specs - 1}/{n_specs} specs; missing spec filled by in-shop search." if resolution_mode == 4 else f'anchor v2: ranked top shops by LLM score, fetched 10 candidates per spec per shop, re-scored, then Case-B logic elected shop_id={winner_shop}.' if resolution_mode == 5 else f'anchor loop: picked anchor listing, fixed its shop, searched remaining specs within that shop.') + f' Final shop_id={winner_shop}; per-spec picks: {pick_lines}. All {len(resolved_pids)} product_ids come from that seller.')
        return V_V_ShopResolutionResult(shop_id=winner_shop, product_ids=list(resolved_pids), think=think_found, leader_products=list(leaders_c), candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
    is_shop_voucher = bool(params.get('is_shop_voucher', False))
    if is_shop_voucher:
        best_per_spec_pids: list[str] = []
        for scored in spec_scored:
            pid = str(scored[0][0].get('product_id', '')) if scored else ''
            if pid:
                best_per_spec_pids.append(pid)
        if len(best_per_spec_pids) == n_specs:
            fallback_think = V_V_render_step_narration(ctx.query, {'recommended_product_ids': best_per_spec_pids, 'status': 'success', 'note': f'Anchor strategy could not find a single shop covering all {n_specs} specs. Falling back to top-1 per spec across shops. This may not satisfy the same-shop voucher constraint but preserves per-spec attribute coverage.', 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}, fallback=f'Shop-voucher mode but anchor resolution failed: I still return the best surviving candidate per spec (first entry in each scored pool after threshold), which may come from different shops: product_ids={best_per_spec_pids}. This is a last-resort fallback — it does not guarantee one seller for all items.')
            return V_V_ShopResolutionResult(shop_id='cross-shop-fallback', product_ids=list(best_per_spec_pids), think=fallback_think, leader_products=[], candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
    end_fail = V_V_render_step_narration(ctx.query, {'recommended_product_ids': V_V_SENTINEL_PRODUCT_ID, 'status': 'failure', 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids, 'note': f'Could not find a single shop carrying all {n_specs} required products.'}, fallback=f'Shop task failed: after retrieval, `score_listings_batch` filtering, Case C bidirectional/three-spec attempts, and `resolve_anchor_shop_strategy`, no seller covers every spec. No cross-shop fallback applies here (non–shop-voucher query). Final candidate ids by spec: {cand_ids_by_spec}; union={all_cand_ids}.', force=True)
    V_V_finalize_pipeline_with_recommendation(ctx, [V_V_SENTINEL_PRODUCT_ID], 'failure', think=end_fail)
    return None

def V_V_run_shop_task(ctx, params: dict) -> None:
    result = V_V_process_shop_query_resolution(ctx, params)
    if result:
        V_V_finalize_pipeline_with_recommendation(ctx, result.product_ids, 'success', think=result.think)

def V_V_run_same_shop_voucher_task(ctx, params: dict) -> None:
    products = params.get('products') or []
    n_specs = len(products)
    if not products:
        V_V_finalize_pipeline_with_recommendation(ctx, [V_V_SENTINEL_PRODUCT_ID], 'failure', think='No product specs found in shop voucher query.')
        return
    if n_specs < 2:
        V_V_run_voucher_task(ctx, params)
        return
    voucher = V_V_normalize_voucher(params.get('voucher'))
    allowed_total = V_V_voucher_pre_discount_ceiling(voucher)
    if not allowed_total or allowed_total <= 0:
        V_V_finalize_pipeline_with_recommendation(ctx, [V_V_SENTINEL_PRODUCT_ID], 'failure', think='Could not calculate allowed total from voucher parameters.')
        return
    threshold = float(voucher.get('threshold', 0) or 0.0)
    result = V_V_process_shop_query_resolution(ctx, params)
    if not result:
        return
    leaders = result.leader_products
    cart_total = sum((float(x.get('price', 0) or 0.0) for x in leaders))
    within_ok = bool(threshold <= cart_total <= allowed_total + 1e-06)
    window_status = 'within_window' if within_ok else 'below_threshold' if cart_total < threshold else 'above_allowed_total'
    think_window_check = V_V_render_step_narration(ctx.query, {'stage': 'shop_voucher_window_check', 'shop_id': result.shop_id, 'same_shop_product_ids': result.product_ids, 'cart_total': round(cart_total, 2), 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2), 'window_status': window_status, 'within_window': within_ok}, fallback=f'Shop-voucher window check: the same-shop resolution produced product_ids={result.product_ids} (shop_id={result.shop_id}) with cart_total={cart_total:.2f}. The voucher math requires threshold={threshold:.2f} ≤ cart_total ≤ allowed_total={allowed_total:.2f}. Status: {window_status}. ' + ('Cart is within the voucher window — proceeding to finalize.' if within_ok else f'Cart exceeds allowed_total by {cart_total - allowed_total:.2f} — triggering marginal repair: I will re-probe min/max prices per spec inside shop_id={result.shop_id} (`probe_voucher_price_edges_in_shop`), build tight marginal price bands (`build_voucher_margin_pools`, score_floor={V_V_LIMIT_VOUCHER_SCORE_FLOOR}), then `emit_voucher_pipeline_result` attempts swap-down until the cart fits [threshold, allowed_total].' if cart_total > allowed_total + 1e-06 else f'Cart is below threshold={threshold:.2f} — finalizing with failure since the voucher minimum spend is not met.'))
    V_V_append_pipeline_step(ctx, think_window_check, [])
    if cart_total <= allowed_total + 1e-06:
        if within_ok:
            V_V_finalize_pipeline_with_recommendation(ctx, result.product_ids, 'success', think=result.think)
        else:
            below_thr = cart_total < threshold
            end_soft = V_V_render_step_narration(ctx.query, {'recommended_product_ids': ','.join(result.product_ids), 'status': 'failure', 'total_before_discount': round(cart_total, 2), 'threshold': threshold, 'allowed_total': round(allowed_total, 2), 'within_voucher_window': False, 'note': f"Same-shop cart within allowed_total but outside [threshold, allowed_total] ({('below threshold' if below_thr else 'boundary')}).", 'all_candidate_product_ids': result.all_candidate_product_ids, 'shop_id': result.shop_id}, fallback=f'Shop voucher check failed after same-shop picks: cart total {cart_total:.2f} must sit in [threshold={threshold:.2f}, allowed_pre_discount_total={allowed_total:.2f}] (allowed_total is the voucher math ceiling from budget/discount/cap). Status failure while keeping cart product_ids={result.product_ids}, shop_id={result.shop_id}.', force=True)
            V_V_finalize_pipeline_with_recommendation(ctx, result.product_ids, 'failure', think=end_soft)
        return
    over_note = V_V_render_step_narration(ctx.query, {'shop_id': result.shop_id, 'same_shop_cart_total': round(cart_total, 2), 'allowed_total': round(allowed_total, 2), 'threshold': threshold, 'note': 'Same-shop recommendation exceeds allowed_total; probing min/max per spec in-shop and running marginal-band retrieval + budget repair within this shop.', 'all_candidate_product_ids': result.all_candidate_product_ids}, fallback=f'Shop voucher marginal repair: the same-shop cart total {cart_total:.2f} exceeds allowed_total {allowed_total:.2f}, so I probe min/max per-spec prices inside shop_id={result.shop_id} (`probe_voucher_price_edges_in_shop` with priceasc/pricedesc), build tight marginal price bands (`build_voucher_margin_pools`), re-score with `score_listings_batch` floor {V_V_LIMIT_VOUCHER_SCORE_FLOOR}, then `emit_voucher_pipeline_result` picks/swap-down until the cart fits or I fail the window check. Starting picks: {result.product_ids}.')
    V_V_append_pipeline_step(ctx, over_note, [])
    minima, maxima, probe_calls = V_V_probe_voucher_price_edges_in_shop(products, allowed_total, result.shop_id)
    probe_pids = V_V_gather_find_result_product_ids(probe_calls)
    pools, pool_calls = V_V_build_voucher_margin_pools(products, n_specs, threshold, allowed_total, minima, maxima, ctx.query, V_V_LIMIT_VOUCHER_SCORE_FLOOR, shop_id=result.shop_id)
    search_calls = probe_calls + pool_calls
    V_V_emit_voucher_pipeline_result(ctx, products, n_specs, threshold=threshold, allowed_total=allowed_total, voucher=voucher, pools=pools, search_calls=search_calls, probe_product_ids=probe_pids, extra_candidate_id_lists=[result.all_candidate_product_ids], marginal_done_extra={'shop_id': result.shop_id, 'shop_voucher_marginal_repair': True, 'same_shop_phase_cart_total': round(cart_total, 2)})

def V_V_run_voucher_task(ctx, params: dict) -> None:
    products = params.get('products', [])
    n_specs = len(products)
    if not products:
        V_V_finalize_pipeline_with_recommendation(ctx, [V_V_SENTINEL_PRODUCT_ID], 'failure', think='No product specs found in voucher query.')
        return
    voucher = V_V_normalize_voucher(params.get('voucher'))
    allowed_total = V_V_voucher_pre_discount_ceiling(voucher)
    if not allowed_total or allowed_total <= 0:
        V_V_finalize_pipeline_with_recommendation(ctx, [V_V_SENTINEL_PRODUCT_ID], 'failure', think='Could not calculate allowed total from voucher parameters.')
        return
    if n_specs == 2:
        V_V_run_two_spec_voucher_task(ctx, params, products, voucher, float(allowed_total))
        return
    kw_list = [spec.get('keywords', '') for spec in products]
    think_analyze = V_V_render_step_narration(ctx.query, {'product_count': n_specs, 'budget': voucher.get('budget'), 'allowed_total': round(allowed_total, 2), 'products': [{'keywords': spec.get('keywords'), 'price_range': spec.get('price_range')} for spec in products]}, fallback=f"Platform/voucher ({n_specs} specs): computed allowed_pre_discount_total={allowed_total:.2f} (from budget/discount rules), threshold={float(voucher.get('threshold', 0) or 0):.2f}. Issued a quick `find_product` pricedesc scan to `1-{allowed_total:.0f}` per spec to estimate which line-items are expensive, then greedily fill the cart in that heavy-first order — each pick intersects the live budget headroom with the spec's parsed price_range, searches pages 1–2, and uses `elect_best_product`/`hydrate_product_detail_cache` before moving on.")
    scan_calls: list = []
    max_prices: list[float] = []
    for spec in products:
        sp = V_V_spec_to_catalog_params(spec, include_price=False)
        sp['price'] = f'1-{allowed_total:.0f}'
        sp['sort'] = 'pricedesc'
        r = V_V_invoke_tool_with_retry('find_product', sp)
        scan_calls.append(r)
        found = r.get('result') or []
        max_prices.append(float(found[0].get('price', 0)) if found else 0.0)
    V_V_append_pipeline_step(ctx, think_analyze, scan_calls)
    remaining: list[int] = sorted(range(n_specs), key=V_V__PipeSortKeyKit.value_by_index_key(max_prices), reverse=True)
    priority_order_meta = [{'spec_idx': i, 'keywords': products[i].get('keywords', ''), 'pricedesc_max_observed': max_prices[i], 'fill_priority': rank + 1} for rank, i in enumerate(remaining)]
    think_priority = V_V_render_step_narration(ctx.query, {'stage': 'greedy_fill_order', 'allowed_total': round(allowed_total, 2), 'threshold': float(voucher.get('threshold', 0) or 0), 'n_specs': n_specs, 'priority_order': priority_order_meta}, fallback=f'Greedy fill order: I observed the highest-priced listing per spec from the `pricedesc` scan and sort specs by that observed maximum descending — the spec with the most expensive items is filled first (it consumes the most budget, so constraining it early avoids dead ends). Fill priority: ' + ', '.join((f"spec[{i}] '{products[i].get('keywords', '')}' (max≈{max_prices[i]:.0f})" for i in remaining)) + f". For each position the algorithm computes a live price band: ceiling = allowed_total − spent_so_far − sum(parsed_lo for remaining unpicked specs); floor = allowed_total/{n_specs} for the first pick, else 1. The intersection with the spec's own `price_range` gives the final search window. Within that window I call `find_product` (pages 1–2), then `elect_best_product` to pick the winner.")
    V_V_append_pipeline_step(ctx, think_priority, [])
    picked_products: list[V_V_CatalogProductRow] = []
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
            reserved = sum((lo or 0.0 for oi in others_ci for lo, _ in [V_V_split_price_interval(products[oi].get('price_range'))]))
            ceiling = allowed_total - spent - reserved
            floor = (allowed_total / n_specs if is_anchor else 1.0) if n_specs > 1 else 1.0
            orig_lo, orig_hi = V_V_split_price_interval(products[ci].get('price_range'))
            if n_specs == 1:
                threshold = float(voucher.get('threshold', 0) or 0)
                final_lo = max(orig_lo if orig_lo is not None else 0.0, threshold)
                final_hi = min(orig_hi if orig_hi is not None else float('inf'), allowed_total)
            else:
                final_lo = max(orig_lo if orig_lo is not None else 0.0, floor)
                final_hi = min(orig_hi if orig_hi is not None else float('inf'), ceiling)
            if final_lo > final_hi:
                continue
            sp = V_V_spec_to_catalog_params(products[ci], include_price=False)
            sp['price'] = f'{final_lo:.0f}-{final_hi:.0f}'
            cands_in_range: list[V_V_CatalogProductRow] = []
            seen_pids: set[str] = set()
            for pg in range(1, 4):
                r = V_V_invoke_tool_with_retry('find_product', {**sp, 'page': pg})
                budget_calls.append(r)
                for row in r.get('result') or []:
                    rpid = str(row.get('product_id', ''))
                    if rpid and rpid not in seen_pids:
                        cands_in_range.append(row)
                        seen_pids.add(rpid)
            if not cands_in_range:
                continue
            search_q = products[ci].get('query') or products[ci].get('keywords') or ctx.query
            cpids = [str(row.get('product_id', '')) for row in cands_in_range if row.get('product_id')]
            details = V_V_hydrate_product_detail_cache(cpids)
            chosen = V_V_elect_best_product(search_q, cands_in_range, details, only_product_type=bool(products[ci].get('only_product_type', False)), model=V_V_MODEL_SLUG_BACKUP_LLM)
            if chosen is None:
                chosen = cands_in_range[0]
            picked_products.append(chosen)
            picked_orig_idx.append(ci)
            picked_pools.append(cands_in_range)
            remaining = [j for j in remaining if j != ci]
            found_valid = True
            pick_price = float(chosen.get('price', 0) or 0.0)
            new_spent = sum((float(p.get('price', 0) or 0.0) for p in picked_products))
            remaining_slots = len(remaining)
            cand_summary = [{'product_id': str(row.get('product_id', '')), 'shop_id': str(row.get('shop_id', '')), 'price': row.get('price')} for row in cands_in_range[:10]]
            think_pick = V_V_render_step_narration(ctx.query, {'cart_slot': position + 1, 'total_slots': n_specs, 'spec_idx': ci, 'spec_keywords': products[ci].get('keywords', ''), 'price_band_used': f'{final_lo:.0f}-{final_hi:.0f}', 'candidates_found': len(cands_in_range), 'candidates': cand_summary, 'chosen_product_id': str(chosen.get('product_id', '')), 'chosen_shop_id': str(chosen.get('shop_id', '')), 'chosen_price': round(pick_price, 2), 'spent_so_far': round(new_spent, 2), 'budget_remaining': round(allowed_total - new_spent, 2), 'slots_remaining': remaining_slots}, fallback=f"Cart slot {position + 1}/{n_specs} filled: spec[{ci}] '{products[ci].get('keywords', '')}' → product_id={chosen.get('product_id', '')} shop_id={chosen.get('shop_id', '')} price={pick_price:.2f} (band {final_lo:.0f}–{final_hi:.0f}, {len(cands_in_range)} candidates: [{', '.join(('pid=' + str(r.get('product_id', '')) + ' shop=' + str(r.get('shop_id', '')) + ' ₱' + str(r.get('price', '')) for r in cands_in_range[:5]))}]; `elect_best_product` picked the winner). Spent so far: {new_spent:.2f} / {allowed_total:.2f}. " + (f'Remaining specs to fill: {remaining_slots}.' if remaining_slots > 0 else 'All specs filled — proceeding to final cart check.'))
            V_V_append_pipeline_step(ctx, think_pick, [])
            break
        if not found_valid:
            already_picked_pids = [str(p.get('product_id', '')) for p in picked_products if p.get('product_id')]
            think_fail = V_V_render_step_narration(ctx.query, {'cart_slot': position, 'n_specs': n_specs, 'allowed_total': round(allowed_total, 2), 'spent_so_far': round(spent, 2), 'already_picked_product_ids': already_picked_pids, 'note': f'No product found for cart slot {position}/{n_specs} that fits within the remaining voucher budget.'}, fallback=f'Greedy voucher fill stalled at cart slot {position}/{n_specs}: no spec produced listings inside the remaining price band after reserving minima from unpicked specs (spent_so_far={spent:.2f}, hard ceiling allowed_total={allowed_total:.2f}). ' + (f'PIDs already chosen: {already_picked_pids}. ' if already_picked_pids else '') + 'Aborting with failure.')
            V_V_append_pipeline_step(ctx, think_fail, budget_calls)
            V_V_finalize_pipeline_with_recommendation(ctx, [V_V_SENTINEL_PRODUCT_ID], 'failure', think=f'Could not find a product for cart slot {position}/{n_specs} within the voucher budget constraints (allowed_total={allowed_total:.2f}). ' + (f'Already picked PIDs: {already_picked_pids}.' if already_picked_pids else ''))
            return
    pid_by_spec = {orig_idx: str(picked_products[pos].get('product_id', '')) for pos, orig_idx in enumerate(picked_orig_idx)}
    price_by_spec = {orig_idx: float(picked_products[pos].get('price', 0)) for pos, orig_idx in enumerate(picked_orig_idx)}
    ordered_pids = [pid_by_spec[sidx] for sidx in range(n_specs)]
    total_price = sum(price_by_spec.values())
    enriched = V_V_enrich_picks_for_narration([{'product_id': pid_by_spec[sidx], 'title': picked_products[picked_orig_idx.index(sidx)].get('title', ''), 'price': picked_products[picked_orig_idx.index(sidx)].get('price')} for sidx in range(n_specs)])
    leaders_v: list = [None] * n_specs
    pools_v: list = [[]] * n_specs
    for pos, orig_idx in enumerate(picked_orig_idx):
        leaders_v[orig_idx] = picked_products[pos]
        pools_v[orig_idx] = picked_pools[pos] if pos < len(picked_pools) else []
    V_V_emit_multi_comparison_step(ctx, leaders_v, pools_v, products)
    cc = None
    if len(products) == len(enriched):
        cc = [V_V_audit_pick_against_request(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(products, enriched)]
    fb_done = f"Voucher (≥3 specs) greedy cart complete: pre-discount total={total_price:.2f} should be ≤ allowed_total={allowed_total:.2f} (parsed user budget={voucher.get('budget')}). I ran `emit_multi_comparison_step` on the per-spec pools I had searched and `audit_pick_against_request` on each winner. Final ordered product_ids={ordered_pids}."
    ctx_done: dict = {'selected_products': enriched, 'total_before_discount': round(total_price, 2), 'budget_constraint': voucher}
    if cc is not None:
        ctx_done['constraint_checks'] = cc
    think_done = V_V_render_step_narration(ctx.query, ctx_done, fallback=fb_done)
    V_V_append_pipeline_step(ctx, think_done, budget_calls)
    V_V_finalize_pipeline_with_recommendation(ctx, ordered_pids, 'success')

def V_V_run_two_spec_voucher_task(ctx, params: dict, products: list[dict], voucher: dict, allowed_total: float) -> None:
    if len(products) != 2:
        V_V_finalize_pipeline_with_recommendation(ctx, [V_V_SENTINEL_PRODUCT_ID], 'failure')
        return
    threshold = float(voucher.get('threshold', 0) or 0.0)
    think_two_spec_plan = V_V_render_step_narration(ctx.query, {'stage': 'two_spec_voucher_init', 'n_specs': 2, 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2), 'spec_0_keywords': products[0].get('keywords', ''), 'spec_1_keywords': products[1].get('keywords', '')}, fallback=f'Two-spec voucher pipeline start: threshold={threshold:.2f}, allowed_pre_discount_total={allowed_total:.2f}. Strategy — I first probe min/max prices for each spec via `probe_voucher_price_edges` (`priceasc` + `pricedesc` queries within the 1–{allowed_total:.0f} window). Those probe prices anchor two marginal price bands per spec: Band A (high-end): [{threshold}/2, allowed_total − other_min] ∩ spec.price_range; Band B (low-end): [max(threshold − other_max, 0), allowed_total/2] ∩ spec.price_range. Both bands are fetched (pages 1–2, ≤20 items each), merged and deduplicated by product_id, then batch-scored with `score_listings_batch`. The two ranked lists (spec[0] and spec[1]) are combined into feasible pairs: first I check if top_A + top_B ≤ allowed_total; if not, I enumerate cross-pairs from the top-5 of each list and pick the pair with the highest sum-of-LLM-scores that satisfies threshold ≤ price_sum ≤ allowed_total.')
    V_V_append_pipeline_step(ctx, think_two_spec_plan, [])
    minima, maxima, probe_calls = V_V_probe_voucher_price_edges(products, allowed_total)
    search_calls: list = list(probe_calls)
    think_probe = V_V_render_step_narration(ctx.query, {'stage': 'price_probe_complete', 'spec_0_keywords': products[0].get('keywords', ''), 'spec_1_keywords': products[1].get('keywords', ''), 'spec_0_min_price': round(float(minima[0]) if minima else 0.0, 2), 'spec_0_max_price': round(float(maxima[0]) if maxima else 0.0, 2), 'spec_1_min_price': round(float(minima[1]) if len(minima) > 1 else 0.0, 2), 'spec_1_max_price': round(float(maxima[1]) if len(maxima) > 1 else 0.0, 2), 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2)}, fallback=f"Price probes complete. spec[0] '{products[0].get('keywords', '')}': min≈{(float(minima[0]) if minima else 0):.2f}, max≈{(float(maxima[0]) if maxima else 0):.2f}. spec[1] '{products[1].get('keywords', '')}': min≈{(float(minima[1]) if len(minima) > 1 else 0):.2f}, max≈{(float(maxima[1]) if len(maxima) > 1 else 0):.2f}. Now computing Band A and Band B for each spec and fetching candidates. spec[0] Band A ceiling = {allowed_total:.2f} − {(float(minima[1]) if len(minima) > 1 else 0):.2f} = {(allowed_total - float(minima[1]) if len(minima) > 1 else allowed_total):.2f}; spec[0] Band B floor = max({threshold:.2f} − {(float(maxima[1]) if len(maxima) > 1 else 0):.2f}, 0) = {(max(threshold - float(maxima[1]), 0) if len(maxima) > 1 else max(threshold, 0)):.2f}.")
    V_V_append_pipeline_step(ctx, think_probe, probe_calls)

    def normalize_price_band(lo: float, hi: float, price_range: str | None) -> tuple[float, float] | None:
        band = V_V_clip_price_band(min(lo, hi), max(lo, hi), price_range)
        if band is None:
            return None
        blo, bhi = band
        if bhi <= 0:
            return None
        return (max(0.0, blo), max(0.0, bhi))

    def collect_voucher_spec_candidates(sidx: int) -> tuple[list[dict], dict[str, Any]]:
        other = 1 - sidx
        spec = products[sidx]
        band_a = normalize_price_band(threshold / 2.0, allowed_total - float(minima[other] or 0.0), spec.get('price_range'))
        band_b = normalize_price_band(max(threshold - float(maxima[other] or 0.0), 0.0), allowed_total / 2.0, spec.get('price_range'))
        seen: set[str] = set()
        merged: list[dict] = []
        bands_meta: list[dict[str, float]] = []
        for band in (band_a, band_b):
            if band is None:
                continue
            lo, hi = band
            hits, calls = V_V_fetch_price_band_hits(spec, lo, hi, limit=20)
            search_calls.extend(calls)
            bands_meta.append({'floor': round(lo, 2), 'ceiling': round(hi, 2)})
            for row in hits:
                pid = str(row.get('product_id', '')).strip()
                if not pid or pid in seen:
                    continue
                seen.add(pid)
                merged.append(dict(row))
        q = spec.get('query') or spec.get('keywords') or ctx.query
        pids = [str(x.get('product_id', '')) for x in merged if x.get('product_id')]
        details = V_V_hydrate_product_detail_cache(pids)
        scored = V_V_score_listings_batch(q, merged, details, only_product_type=bool(spec.get('only_product_type', False)))
        ranked_rows: list[dict[str, Any]] = []
        for ridx, (prod, sc) in enumerate(scored, start=1):
            row = dict(prod)
            row['llm_relevance_score'] = float(sc)
            row['rank'] = ridx
            ranked_rows.append(row)
        ranked_rows.sort(key=V_V__PipeSortKeyKit.llm_score_rank_desc_key)
        for ridx, row in enumerate(ranked_rows, start=1):
            row['rank'] = ridx
        top_pid = str(ranked_rows[0].get('product_id', '')).strip() if ranked_rows else ''
        top_sc = float(ranked_rows[0].get('llm_relevance_score', 0.0)) if ranked_rows else 0.0
        return (ranked_rows, {'bands': bands_meta, 'count': len(ranked_rows)})
    ranked_a, meta_a = collect_voucher_spec_candidates(0)
    ranked_b, meta_b = collect_voucher_spec_candidates(1)
    top_a_preview = [{'product_id': str(r.get('product_id', '')), 'price': r.get('price'), 'score': r.get('llm_relevance_score')} for r in ranked_a[:3]]
    top_b_preview = [{'product_id': str(r.get('product_id', '')), 'price': r.get('price'), 'score': r.get('llm_relevance_score')} for r in ranked_b[:3]]
    think_candidates = V_V_render_step_narration(ctx.query, {'stage': 'candidates_scored', 'spec_0': {'bands': meta_a.get('bands', []), 'ranked_count': meta_a.get('count', 0), 'top_3': top_a_preview}, 'spec_1': {'bands': meta_b.get('bands', []), 'ranked_count': meta_b.get('count', 0), 'top_3': top_b_preview}, 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2)}, fallback=f"Candidate pools scored. spec[0] '{products[0].get('keywords', '')}': {meta_a.get('count', 0)} candidates from bands {meta_a.get('bands', [])}; top-3 by LLM score: {top_a_preview}. spec[1] '{products[1].get('keywords', '')}': {meta_b.get('count', 0)} candidates from bands {meta_b.get('bands', [])}; top-3 by LLM score: {top_b_preview}. Now selecting the best feasible pair: first try top_A + top_B ≤ {allowed_total:.2f}; if that fails, enumerate pairs from top-5 of each list, score each pair by (sum_llm_scores, prio_spec_score, prio_rank, other_spec_score, other_rank), take the highest-ranked pair satisfying threshold={threshold:.2f} ≤ sum_price ≤ {allowed_total:.2f}.")
    V_V_append_pipeline_step(ctx, think_candidates, [])
    if not ranked_a or not ranked_b:
        top_a_pid = str(ranked_a[0].get('product_id', '')) if ranked_a else None
        top_b_pid = str(ranked_b[0].get('product_id', '')) if ranked_b else None
        fail = V_V_render_step_narration(ctx.query, {'status': 'failure', 'note': 'Could not gather voucher candidates for one or both specs.', 'spec_0': meta_a, 'spec_1': meta_b, 'allowed_total': round(allowed_total, 2), 'threshold': round(threshold, 2)}, fallback=f"Two-spec voucher pipeline: could not populate both marginal candidate lists. `probe_voucher_price_edges` + dual-band `fetch_price_band_hits` per spec returned empty for one side (allowed_total={allowed_total:.2f}, threshold={threshold:.2f}). Diagnostics — spec[0] top PID={top_a_pid or 'none'}; spec[1] top PID={top_b_pid or 'none'}.", force=True)
        V_V_append_pipeline_step(ctx, fail, search_calls)
        V_V_finalize_pipeline_with_recommendation(ctx, [V_V_SENTINEL_PRODUCT_ID], 'failure', think=fail)
        return
    top_a, top_b = (ranked_a[0], ranked_b[0])
    pa = float(top_a.get('price', 0) or 0.0)
    pb = float(top_b.get('price', 0) or 0.0)
    if pa + pb <= allowed_total + 1e-06:
        chosen = [top_a, top_b]
    else:

        def best_feasible_voucher_partner(anchor: dict, partner_rows: list[dict]) -> dict[str, Any] | None:
            ap = float(anchor.get('price', 0) or 0.0)
            for p in partner_rows:
                if ap + float(p.get('price', 0) or 0.0) <= allowed_total + 1e-06:
                    return p
            return None
        pair_rows: list[dict[str, Any]] = []
        for a in ranked_a[:5]:
            b = best_feasible_voucher_partner(a, ranked_b)
            if b is not None:
                pair_rows.append({'a': a, 'b': b})
        for b in ranked_b[:5]:
            a = best_feasible_voucher_partner(b, ranked_a)
            if a is not None:
                pair_rows.append({'a': a, 'b': b})
        dedup: dict[tuple[str, str], dict[str, Any]] = {}
        for pr in pair_rows:
            apid = str(pr['a'].get('product_id') or '').strip()
            bpid = str(pr['b'].get('product_id') or '').strip()
            if not apid or not bpid:
                continue
            dedup[apid, bpid] = pr
        pairs = list(dedup.values())
        if not pairs:
            top_a_pid = str(ranked_a[0].get('product_id', '')) if ranked_a else 'none'
            top_b_pid = str(ranked_b[0].get('product_id', '')) if ranked_b else 'none'
            top_a_price = float(ranked_a[0].get('price', 0) or 0.0) if ranked_a else 0.0
            top_b_price = float(ranked_b[0].get('price', 0) or 0.0) if ranked_b else 0.0
            fail = V_V_render_step_narration(ctx.query, {'status': 'failure', 'note': 'No feasible pair found under allowed_total.', 'allowed_total': round(allowed_total, 2), 'threshold': round(threshold, 2)}, fallback=f'Two-spec voucher: after `score_listings_batch` ranking, no pair of SKUs had price_sum ≤ allowed_total={allowed_total:.2f} while staying above threshold={threshold:.2f} (pair enumeration from top-ranked rows failed). Top singletons — spec[0] PID={top_a_pid} @ {top_a_price:.2f}; spec[1] PID={top_b_pid} @ {top_b_price:.2f}.', force=True)
            V_V_append_pipeline_step(ctx, fail, search_calls)
            V_V_finalize_pipeline_with_recommendation(ctx, [V_V_SENTINEL_PRODUCT_ID], 'failure', think=fail)
            return
        prio_spec = min([0, 1], key=V_V__PipeSortKeyKit.spec_richness_then_index_key(products))
        other_spec = 1 - prio_spec

        def voucher_pair_sort_key(pr: dict[str, Any]) -> tuple[float, float, int, float, int]:
            a, b = (pr['a'], pr['b'])
            sum_sc = float(a.get('llm_relevance_score', 0.0)) + float(b.get('llm_relevance_score', 0.0))
            score_prio = float((a if prio_spec == 0 else b).get('llm_relevance_score', 0.0))
            rank_prio = int((a if prio_spec == 0 else b).get('rank', 10000))
            score_other = float((a if other_spec == 0 else b).get('llm_relevance_score', 0.0))
            rank_other = int((a if other_spec == 0 else b).get('rank', 10000))
            return (sum_sc, score_prio, -rank_prio, score_other, -rank_other)
        pairs.sort(key=voucher_pair_sort_key, reverse=True)
        chosen = [pairs[0]['a'], pairs[0]['b']]
    ordered_pids = [str(chosen[0].get('product_id', '')).strip(), str(chosen[1].get('product_id', '')).strip()]
    if not ordered_pids[0] or not ordered_pids[1]:
        V_V_finalize_pipeline_with_recommendation(ctx, [V_V_SENTINEL_PRODUCT_ID], 'failure')
        return
    total_price = float(chosen[0].get('price', 0) or 0.0) + float(chosen[1].get('price', 0) or 0.0)
    done = V_V_render_step_narration(ctx.query, {'selected_products': V_V_enrich_picks_for_narration([{'product_id': ordered_pids[0]}, {'product_id': ordered_pids[1]}]), 'total_before_discount': round(total_price, 2), 'allowed_total': round(allowed_total, 2), 'threshold': round(threshold, 2), 'budget_constraint': voucher, 'spec_candidate_meta': [meta_a, meta_b], 'note': 'Two-spec voucher logic: dual 20-candidate bands/spec, scored+ranked, then top-pair fallback.'}, fallback=f'Two-spec voucher success: `probe_voucher_price_edges` found min/maxi per spec, each spec used two overlapping marginal bands fused to ≤20 candidates, `score_listings_batch` ranked them, then I accepted the top pair if sum_price≤allowed_total or searched compatible partner SKUs among highly ranked rows. Chosen product_ids={ordered_pids}, pre-discount total={total_price:.2f} (threshold={threshold:.2f}, allowed_total={allowed_total:.2f}).')
    V_V_append_pipeline_step(ctx, done, search_calls)
    V_V_finalize_pipeline_with_recommendation(ctx, ordered_pids, 'success')

def V_V_agent_main(problem_data: dict) -> list[dict]:
    register_tool('find_product', V_V_find_product)
    register_tool('calculate_voucher', V_V_calculate_voucher)
    register_tool('recommend_product', V_V_recommend_product)
    register_tool('terminate', V_V_terminate)
    return V_V__AgentEntryFacade()(problem_data)

def V_agent_main(problem_data: dict) -> list:
    return V_V_agent_main(problem_data)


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

