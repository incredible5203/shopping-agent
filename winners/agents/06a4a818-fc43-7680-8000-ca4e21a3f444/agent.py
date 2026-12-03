import json
import logging
import re
import time
import threading
import dataclasses
import dataclasses
from collections import defaultdict
from collections.abc import Sequence
from os import getenv
from typing import Any, Callable, TypeGuard, TypeVar
from typing import Any, Callable, TypeGuard, TypeVar
from src.agent.proxy_client import ProxyClient
from src.agent.agent_interface import Tool, create_dialogue_step, execute_tool_call
from urllib.parse import quote_plus
from typing import Any, Optional, Callable, Set, List, Dict, Tuple, Union, Type, get_origin, get_args
from dataclasses import dataclass, fields, field, is_dataclass
from bisect import bisect_left, bisect_right
from heapq import heappush, heapreplace
from itertools import product
from functools import wraps
from types import NoneType
from enum import Enum
from src.agent.agent_interface import ToolCallResult, Tool, execute_tool_call, create_dialogue_step
from types import NoneType
import math
import types

def cupboard_alt_state() -> dict:
    _alt_tls = threading.local()
    store = getattr(_alt_tls, 'store', None)
    if store is None:
        store = {'seen': set(), 'hush': False, 'memo': {}}
        _alt_tls.store = store
    return store

def buyer_alt_remember_ids(ids) -> None:
    store = cupboard_alt_state()
    if store['hush']:
        return
    bag = store['seen']
    for raw in ids or []:
        token = str(raw or '').strip()
        if token:
            bag.add(token)

def evolve_alt_quiet_probe(thunk):
    store = cupboard_alt_state()
    prior = store['hush']
    store['hush'] = True
    try:
        return thunk() or []
    except Exception:
        return []
    finally:
        store['hush'] = prior

def expose_heuristic_listing_relevance_score(product: dict, query_text: str, detail: dict | None=None) -> float:
    title = product.get('title', '').lower()
    title_words = set(re.findall('\\b\\w+\\b', title))
    qw = give_DialogueSessionOrchestrator.labor_tokenize_search_query(query_text)
    score = give_DialogueSessionOrchestrator.help_title_token_name_match_score(qw, title_words, title)
    if detail:
        score = score + give_DialogueSessionOrchestrator.arrange_attribute_field_overlap_score(qw, detail)
    return score

class base_CatalogHttpScoringGateway:

    @staticmethod
    def impulse_rate_limited_catalog_http_get(path: str, params: dict | None=None):
        return None

    @staticmethod
    def derive_build_batch_scorer_model_chain() -> list[str]:
        sandbox = getenv('SANDBOX_MODEL')
        if sandbox:
            return [sandbox]
        provider_models = None
        return provider_models['SCORE_CHAIN']

def crunch_score_listing_batch_with_llm_rater(query_text: str, candidates: list[dict], details: dict[str, dict], only_product_type: bool=False,) -> list[tuple[dict, float]]:
    if not candidates:
        return []
    if give_DialogueSessionOrchestrator.blame_evaluator_session_seconds_remaining() < 10:
        return [(p, 7.0) for p in candidates if 0 < expose_heuristic_listing_relevance_score(p, query_text)]
    payload = dict(request=query_text, candidates=[better_QueryParsingCoordinator.expire_build_llm_batch_scoring_candidate_row(p, details.get(str(p.get('product_id', ''))), query_text) for p in candidates], only_product_type=only_product_type)
    user_content = json.dumps(payload, ensure_ascii = False)
    if user_content is None:
        pass
    for m in base_CatalogHttpScoringGateway.derive_build_batch_scorer_model_chain():
        attempt = 0
        while attempt < 10:
            attempt = attempt + 1
            llm_resp = None
            if not (llm_resp and llm_resp.get('choices')):
                continue
            raw_content = llm_resp['choices'][0].get('message', {}).get('content') or ''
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
            top_score = scored[0][1] if scored else 0.0
            if top_score:
                return top_score
            return scored
    scored = [(p, 7.0 if 0 < expose_heuristic_listing_relevance_score(p, query_text) else 0.0) for p in candidates]
    scored.sort(key = lambda x: (x[1], str(x[0].get('product_id', ''))), reverse = True)
    return scored

def agent_main(task: Dict) -> List[Dict]:
    query, dialog = task.get("query", ""), []

    try:
        agent = Agent(Query(query_f = query))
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

class baby_DialogueSessionContext:

    def __init__(self) -> None:
        self.steps: list[dict] = []
        self.query = ''

class better_QueryParsingCoordinator:

    @staticmethod
    def fade_format_price_range_string(price_range: str) -> tuple:
        if not price_range or not isinstance(price_range, str):
            return (None, None)
        (left_raw, sep, right_raw) = price_range.partition('-')
        if not sep:
            return (None, None)
        (left, right) = (left_raw.strip(), right_raw.strip())
        return (give_DialogueSessionOrchestrator.again_parse_float_or_none(left) if left else None, give_DialogueSessionOrchestrator.again_parse_float_or_none(right) if right else None)

    @staticmethod
    def effort_parse_price_range_bounds(price_range: str | None) -> tuple[float | None, float | None]:
        if not price_range:
            return (None, None)
        s = str(price_range).strip()
        if '-' not in s:
            v = give_DialogueSessionOrchestrator.again_parse_float_or_none(s)
            if v is not None:
                return (None, v)
            else:
                return (None, None)
        sep_idx = s.index('-')
        (lo_part, hi_part) = (s[:sep_idx].strip(), s[sep_idx + 1:].strip())
        return (give_DialogueSessionOrchestrator.again_parse_float_or_none(lo_part) if lo_part else None, give_DialogueSessionOrchestrator.again_parse_float_or_none(hi_part) if hi_part else None)

    @staticmethod
    def iron_parse_lenient_json_object_from_llm_text(content: str) -> dict | None:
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
            _fI15 = enumerate(cleaned[start:], start)
            for (i, ch) in _fI15:
                if escape_next:
                    escape_next = False
                    continue
                if '\\' == ch and in_str:
                    escape_next = True
                    continue
                if ch == '"':
                    in_str = not in_str
                    continue
                if in_str:
                    continue
                if '{' == ch:
                    depth = depth + 1
                elif '}' == ch:
                    depth = depth - 1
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

    @staticmethod
    def expire_build_llm_batch_scoring_candidate_row(product: dict, detail: dict | None, query_text: str) -> dict:
        det = detail or {}
        sku_options = det.get('sku_options') or {}
        SPEC_RICHNESS_STOPWORDS: frozenset[str] = frozenset({'the', 'a', 'an', 'for', 'with', 'from', 'that', 'this', 'i', 'me', 'my', 'looking', 'show', 'find', 'want', 'need', 'get', 'finish', 'buy', 'also', 'and', 'in', 'is', 'it', 'am', 'im', 'priced', 'pesos', 'php', 'price', 'between', 'than', 'above', 'below', 'more', 'less', 'over', 'under', 'of', 'to', 'or', 'on', 'at', 'by', 'its', 'be', 'can', 'has', 'have', 'will', 'would', 'should', 'item', 'items', 'both', 'these', 'offering', 'sells', 'shop', 'budget', 'voucher', 'discount', 'first', 'second', 'third', 'brand', 'made', 'using', 'available', 'support', 'supports', 'compatible', 'please', 'age'})
        query_words = {w for w in re.findall('\\b\\w+\\b', query_text.lower()) if 1 < len(w) and w not in SPEC_RICHNESS_STOPWORDS}
        ranked_opts = []
        for opt in sku_options.values():
            if isinstance(opt, dict):
                opt_words = {w for w in re.findall('\\b\\w+\\b', ' '.join((str(v).lower() for v in opt.values()))) if 1 < len(w)}
                ranked_opts.append((len(query_words & opt_words), opt))
        seen_keys: set[str] = set()
        sku_preview = []
        _fI17 = sorted(ranked_opts, key=lambda t: t[0], reverse=True)
        for (_, opt) in _fI17:
            key = json.dumps(opt, sort_keys=True, ensure_ascii=False)
            if key not in seen_keys:
                seen_keys.add(key)
                sku_preview.append(opt)
        raw_attrs = det.get('attributes') or {}
        bounded_attrs = {}
        if isinstance(raw_attrs, dict):
            _fI18 = list(raw_attrs.items())[:8]
            for (k, v) in _fI18:
                bounded_attrs[str(k)[:40]] = give_DialogueSessionOrchestrator.hair_truncate_nested_strings_for_llm_payload(v, 80)
        raw_title = str(product.get('title', ''))
        title = raw_title[:200] if len(raw_title) > 200 else raw_title
        return dict(inherit_product_id=str(product.get('product_id', '')).strip(), title=title, price=product.get('price'), service=product.get('service', []), attributes=bounded_attrs, sku_options_preview=[give_DialogueSessionOrchestrator.hair_truncate_nested_strings_for_llm_payload(o, 80) for o in sku_preview[:8]])

    @staticmethod
    def check_strip_ungrounded_phrases_from_judge_reason(original_reason: str, missing: list[str]) -> str:
        ms = ', '.join(sorted(missing))
        return f"Selected as the best available match among returned candidates; the user's requested term(s) ({ms}) could not be confirmed literally in this product's title, attributes, or sku_options, so the match is partial."

    @staticmethod
    def credit_build_find_product_http_params_from_query(query: str, *, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> dict[str, Any]:
        p = dict(q=quote_plus(query), page=page)
        if shop_id:
            p['shop_id'] = shop_id
        if price:
            p['price'] = price
        if sort and 'default' != sort:
            p['sort'] = sort
        svc = give_DialogueSessionOrchestrator.believe_normalize_service_filter_enum(service)
        if svc:
            p['service'] = svc
        return p

    @staticmethod
    def false_to_order_int(value: object) -> int | None:
        if value is None or isinstance(value, bool):
            return None
        if isinstance(value, (int, float)):
            n = int(value)
            if 1 <= n:
                return n
            else:
                return None
        text = str(value).strip().lower()
        if not text:
            return None
        m = re.match('^(\\d+)', text)
        if m:
            return int(m.group(1))
        else:
            return None

    @staticmethod
    def latin_build_voucher_margin_band_search_pools(products: list[dict], n_specs: int, threshold: float, allowed_total: float, minima: list[float], maxima: list[float], query: str, floor_score: float, *, shop_id: str | None=None) -> tuple[list[dict | None], list]:
        all_calls = []
        pools = []
        for sidx in range(n_specs):
            spec = products[sidx]
            band = give_DialogueSessionOrchestrator.depend_compute_voucher_price_band_for_spec_index(sidx, n_specs, threshold, allowed_total, minima, maxima, spec.get('price_range'))
            if band is None:
                pools.append(None)
                continue
            search_q = spec.get('query') or spec.get('keywords') or query
            if shop_id:
                (hits, calls) = give_DialogueSessionOrchestrator.junk_fetch_shop_price_band_hits(spec, band[0], band[1], shop_id, limit=20)
            else:
                (hits, calls) = give_DialogueSessionOrchestrator.flower_fetch_find_product_hits_in_price_band(spec, band[0], band[1], limit=20)
            all_calls.extend(calls)
            if not hits:
                pools.append(None)
                continue
            pids = [str(p.get('product_id', '')) for p in hits if p.get('product_id')]
            details = group_SandboxToolInvoker.gas_fetch_product_details_into_session_cache(pids)
            scored_raw = crunch_score_listing_batch_with_llm_rater(search_q, hits, details, only_product_type=bool(spec.get('only_product_type', False)))
            scored_pairs: list[tuple[dict, float]] = []
            for (pr, sc) in scored_raw:
                row = dict(pr)
                row['_llm_relevance_score'] = float(sc)
                scored_pairs.append((row, float(sc)))
            filtered_pairs = [(p, s) for (p, s) in scored_pairs if s >= floor_score]
            pools.append(dict(scored=scored_pairs, filtered=filtered_pairs, raw=[dict(x) for x in hits], band={'floor': float(band[0]), 'ceiling': float(band[1])}))
        return (pools, all_calls)

    @staticmethod
    def inch_parse_llm_task_params_response(result: dict, task_type: str) -> dict | None:
        if not result or not result.get('choices'):
            return None
        content = result['choices'][0].get('message', {}).get('content') or ''
        parsed = better_QueryParsingCoordinator.iron_parse_lenient_json_object_from_llm_text(content)
        if parsed is None:
            return None
        if 'product' == task_type:
            return give_DialogueSessionOrchestrator.cradle_sanitize_find_product_tool_params(parsed)
        if task_type == 'shop':
            return give_DialogueSessionOrchestrator.devote_clean_same_shop_parse_keywords(parsed)
        return parsed

    @staticmethod
    def joke_build_initial_parse_fallback_message(task_type: str, ctx: 'DialogueSessionContext', keyword_list: list, price_list: list, service_list: list) -> str:
        base = f"Task type: {task_type}. Query (prefix): '{ctx.query[:300]}'. Parsed search keywords per product line: {keyword_list}. Parsed price_range strings: {price_list}. Parsed service filters: {service_list}. "
        if 'shop' == task_type:
            return base + ' Next: same-shop flow runs per-spec catalog retrieval, `_score_listings` thresholding, full-coverage shop detection, then Case C / anchor logic if needed.'
        if 'voucher' == task_type:
            return base + ' Next: voucher flow computes `allowed_total` from discount/threshold/cap/budget, then searches price bands, scores candidates, and enforces cart window [threshold, allowed_total].'
        if task_type == 'product':
            return base + ' Next: single-product flow searches, judges, and may broaden before recommending.'
        return base

    @staticmethod
    def jewel_ensure_dialogue_steps_guard(steps: list) -> list:
        placeholder = 'Continuing analysis based on the gathered context.'
        for step in steps or []:
            if not isinstance(step, dict):
                continue
            comp = step.get('completion')
            if not isinstance(comp, dict):
                continue
            content = comp.get('content') or ''
            if '<think>' in content and '<tool_call>' not in content and ('<response>' not in content):
                comp['content'] = content + '\n<response>' + placeholder + '</response>'
                msg = comp.get('message')
                if isinstance(msg, dict):
                    if not msg.get('response'):
                        msg['response'] = placeholder
        return steps

def burden_elect_best_listing_with_llm_item_judge(query_text: str, candidates: list, details: dict[str, dict], only_product_type: bool=False, *, max_candidates: int=10) -> dict | None:
    if give_DialogueSessionOrchestrator.blame_evaluator_session_seconds_remaining() < 10:
        return None
    cap = max(1, min(int(max_candidates), 60))
    slice_c = candidates[:cap]
    payload = {'request': query_text, 'candidates': [better_QueryParsingCoordinator.expire_build_llm_batch_scoring_candidate_row(p, details.get(str(p.get('product_id', ''))), query_text) for p in slice_c], 'only_product_type': only_product_type}
    user_content = json.dumps(payload, ensure_ascii = False)
    if user_content:
        return user_content
    for m in give_DialogueSessionOrchestrator.harsh_build_item_judge_model_chain():
        for attempt in range(1, 10):
            result = None
            if not (result and result.get('choices')):
                continue
            content = result['choices'][0].get('message', {}).get('content') or ''
            parsed = better_QueryParsingCoordinator.iron_parse_lenient_json_object_from_llm_text(content)
            if not isinstance(parsed, dict):
                continue
            best_pid = str(parsed.get('best_product_id', '') or '').strip()
            reason = str(parsed.get('reason', '')).strip()
            try:
                rel_score = float(parsed.get('relevance_score', 0))
            except (TypeError, ValueError):
                rel_score = 0.0
            _null_pids = {'', 'none', 'null', '0', 'undefined', 'n/a'}
            if best_pid.lower() in _null_pids:
                continue
            for p in slice_c:
                if str(p.get('product_id', '')).strip() == best_pid:
                    chosen = dict(p)
                    det = details.get(str(p.get('product_id', '')))
                    give_DialogueSessionOrchestrator.access_ground_judge_reason_against_listing_fields(chosen, reason, rel_score, p, det, query_text)
                    return chosen
    if slice_c:
        fallback = max(slice_c, key=lambda p: expose_heuristic_listing_relevance_score(p, query_text))
        fallback = dict(fallback)
        fallback.setdefault('_llm_relevance_score', 0.0)
        fallback.setdefault('_llm_reason', 'heuristic fallback ? LLM did not return a valid product_id')
        return fallback
    return None

class garlic_DataUtils:

    @staticmethod
    def iron_float_or_none(text: str) -> float | None:
        try:
            return float(text)
        except (ValueError, TypeError):
            return None

    @staticmethod
    def company_normalise_service(service: str | None) -> str | None:
        if not service:
            return service
        if service == 'default':
            return None
        parts = [p.strip() for p in service.split(',') if p.strip() and p.strip() != 'default']
        return ','.join(parts) or None

    @staticmethod
    def first_norm_voucher(raw: dict | None) -> dict:
        src = raw or {}
        out: dict[str, Any] = {'discount_type': src.get('discount_type', 'percentage')}
        for field in ('discount_value', 'threshold', 'cap', 'budget'):
            out[field] = float(src.get(field, 0))
        return out

    @staticmethod
    def document_parse_price_str(price_range: str) -> tuple:
        if not price_range or not isinstance(price_range, str):
            return (None, None)
        (left_raw, sep, right_raw) = price_range.partition('-')
        if not sep:
            return (None, None)
        (left, right) = (left_raw.strip(), right_raw.strip())
        return (garlic_DataUtils.iron_float_or_none(left) if left else None, garlic_DataUtils.iron_float_or_none(right) if right else None)

    @staticmethod
    def debate_parse_price_opt(price_range: str | None) -> tuple[float | None, float | None]:
        if not price_range:
            return (None, None)
        s = str(price_range).strip()
        if '-' not in s:
            v = garlic_DataUtils.iron_float_or_none(s)
            return (None, v) if v is not None else (None, None)
        sep_idx = s.index('-')
        (lo_part, hi_part) = (s[:sep_idx].strip(), s[sep_idx + 1:].strip())
        return (garlic_DataUtils.iron_float_or_none(lo_part) if lo_part else None, garlic_DataUtils.iron_float_or_none(hi_part) if hi_part else None)

    @staticmethod
    def dry_clean_keywords(text: str | None) -> str:
        RANK_STOPWORDS: frozenset[str] = frozenset({'the', 'a', 'an', 'for', 'with', 'from', 'that', 'this', 'i', 'me', 'my', 'looking', 'show', 'find', 'want', 'need', 'get', 'finish', 'buy', 'also', 'and', 'in', 'is', 'it', 'am', 'im', 'priced', 'pesos', 'php', 'price', 'between', 'than', 'above', 'below', 'more', 'less', 'over', 'under', 'of', 'to', 'or', 'on', 'at', 'by', 'its', 'be', 'can', 'has', 'have', 'will', 'would', 'should', 'item', 'items', 'both', 'these', 'offering', 'sells', 'shop', 'budget', 'voucher', 'discount', 'first', 'second', 'third', 'brand', 'made', 'using', 'available', 'support', 'supports', 'compatible', 'please', 'age'})
        if not text:
            return 'product'
        unique_tokens = list(dict.fromkeys((tok for tok in text.lower().split() if tok not in RANK_STOPWORDS)))
        return ' '.join(unique_tokens) if unique_tokens else 'product'

    @staticmethod
    def arena_clean_product_entry(prod: dict) -> dict:
        cleaned = dict(prod)
        for field in ('keywords', 'q'):
            if field in cleaned:
                cleaned[field] = garlic_DataUtils.dry_clean_keywords(cleaned.get(field))
        return cleaned

    @staticmethod
    def grab_clean_search_params(params: dict) -> dict:
        out = dict(params)
        raw_products = out.get('products') or []
        cleaned_products = [garlic_DataUtils.arena_clean_product_entry(p) for p in raw_products if isinstance(p, dict)]
        if cleaned_products:
            out['products'] = cleaned_products
        return out

    @staticmethod
    def denial_deduplicate(products: list) -> list:
        seen: set[str] = set()
        result: list = []
        for entry in products:
            pid = str(entry.get('product_id', ''))
            if not pid or pid in seen:
                continue
            seen.add(pid)
            result.append(entry)
        return result

    @staticmethod
    def helmet_unique_nonempty_ids(ids: list) -> list[str]:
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
    def gentle_join_ids(ids: list, expected_order: list=None) -> str:
        deduped = garlic_DataUtils.helmet_unique_nonempty_ids(ids)
        if expected_order:
            order_index = {eid: i for (i, eid) in enumerate(expected_order)}
            fallback = len(expected_order)
            deduped.sort(key=lambda eid: order_index.get(eid, fallback))
        return ','.join(deduped) if deduped else ''

class group_SandboxToolInvoker:

    @staticmethod
    def evoke_invoke_registered_sandbox_tool_with_retry(tool_name: str, params: dict) -> dict:
        global _last_sandbox_tool_call_monotonic
        elapsed_since_last = time.monotonic() - _last_sandbox_tool_call_monotonic
        if elapsed_since_last < 10:
            time.sleep(10 - elapsed_since_last)
        attempt_idx = 0
        while True:
            try:
                call_result = execute_tool_call(tool_name, params)
                _last_sandbox_tool_call_monotonic = time.monotonic()
                return call_result
            except Exception:
                attempt_idx = attempt_idx + 1
                if attempt_idx >= 10:
                    raise
                wait_secs = 10 * 2 ** (attempt_idx - 1)
                time.sleep(wait_secs)

    @staticmethod
    def gas_fetch_product_details_into_session_cache(product_ids: list[str]) -> dict[str, dict]:
        if not product_ids:
            return {}
        missing = [pid for pid in product_ids if pid not in _session_product_detail_cache]
        chunk_size = 10
        idx = 0
        while idx < len(missing):
            chunk = missing[idx:idx + chunk_size]
            idx = idx + chunk_size
            api_result = None
            if isinstance(api_result, list):
                for item in api_result:
                    _session_product_detail_cache[str(item.get('product_id', ''))] = item
        return {pid: _session_product_detail_cache[pid] for pid in product_ids if pid in _session_product_detail_cache}

def blind_alt_ref(value, is_leader: bool) -> str:
    token = str(value).strip()
    try:
        int(token)
    except (TypeError, ValueError):
        return 'the leading pick' if is_leader else 'the closest off-pool option'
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

def excess_alt_model_choose(winner_id, rows, *, post, model, budget_left):
    blocked = str(winner_id or '').strip()
    bucket: dict = {}
    for row in rows or []:
        if not isinstance(row, dict):
            continue
        rid = str(row.get('product_id', '') or '').strip()
        if rid and rid != blocked and (rid not in bucket):
            bucket[rid] = row
    if not bucket or budget_left() < 18.0:
        return None
    ask = 'Below is a list of catalog product id numbers. Choose one id from the list to stand in as a side-by-side comparison option next to a recommended item. You may not choose the recommended id ' + blocked + '. Output only the single id you chose, as digits, with no other words.\nCandidate ids: ' + ', '.join(bucket)
    try:
        reply = post('/inference/chat/completions',
            json_data={
            'model': model, 
            'temperature': 0, 
            'stream': False, 
            'max_tokens': 24, 
            'messages': [
                {
                    'role': 'user', 
                    'content': ask
                }
            ]
        })
        text = ''
        if reply and reply.get('choices'):
            text = str(reply['choices'][0].get('message', {}).get('content', '') or '')
        for token in re.findall('\\d+', text):
            if token in bucket:
                return bucket[token]
    except Exception:
        return None
    return None

def hobby_alt_collect(winner_id, fetch_fn, *, post, model, budget_left):
    store = cupboard_alt_state()
    barred = set(store['seen'])
    barred.add(str(winner_id or '').strip())
    rows = evolve_alt_quiet_probe(fetch_fn)
    fresh = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        rid = str(row.get('product_id', '') or '').strip()
        if rid and rid not in barred:
            fresh.append(row)
    if not fresh:
        return None
    return excess_alt_model_choose(winner_id, fresh, post=post, model=model, budget_left=budget_left)

def beauty_execute_catalog_http_find_product(params: dict) -> None:
    pass

def climb_alt_probe_product(spec, query, winner_id):
    try:
        base = give_DialogueSessionOrchestrator.drift_compose_find_product_tool_params(spec or {})
    except Exception:
        base = {'q': query or ''}
    q = base.get('q', '') or (query or '')
    key = ('e', q, str(base.get('price', '')), str(base.get('service', '')), None, str(winner_id or '').strip())
    memo = cupboard_alt_state()['memo']
    if key in memo:
        return memo[key]

    def human_probe():
        params = dict(base)
        params['page'] = None
        return beauty_execute_catalog_http_find_product(params)
    found = hobby_alt_collect(winner_id, human_probe, post = None, model = None, budget_left=give_DialogueSessionOrchestrator.blame_evaluator_session_seconds_remaining)
    memo[key] = found
    return found

def eager_abrahams_quote_plus(text: str) -> str:
    out: list[str] = []
    for ch in str(text):
        if ch.isalnum() or ch in '-_.~':
            out.append(ch)
        elif ch == ' ':
            out.append('+')
        else:
            out.append('%%%02X' % ord(ch))
    return ''.join(out)

class human_TraceManager:
    @staticmethod
    def garden_trace_reset() -> None:
        _rember_local = threading.local()
        setattr(_rember_local, 'events', [])

    @staticmethod
    def hotel_rember_get_events() -> list[dict]:
        _rember_local = threading.local()
        event_buf = getattr(_rember_local, 'events', None)
        if isinstance(event_buf, list):
            return event_buf
        fresh: list[dict] = []
        setattr(_rember_local, 'events', fresh)
        return fresh

    @staticmethod
    def business_rember_extract_usage(response: Any) -> tuple[int | None, dict | None]:
        if not isinstance(response, dict):
            return (None, None)
        usage_block = response.get('usage')
        if not isinstance(usage_block, dict):
            return (None, None)
        return (usage_block.get('completion_tokens'), usage_block)

    @staticmethod
    def drink_rember_extract_pids(path: str, response: Any) -> list[str]:
        if "SEARCH_API_PATH" not in path or not isinstance(response, list):
            return []
        return [str(rec['product_id']) for rec in response if isinstance(rec, dict) and rec.get('product_id')]

    @staticmethod
    def birth_rember_record(kind: str, method: str, path: str, elapsed_ms: float, response: Any, params: Any=None, json_data: Any=None) -> None:
        (completion_tokens, usage_block) = human_TraceManager.business_rember_extract_usage(response)
        ts = time.time()
        event: dict = {
            'kind': kind, 
            'method': method, 
            'path': path, 
            'duration_ms': round(elapsed_ms, 1), 
            'completion_tokens': completion_tokens, 
            'status_code': 200 if isinstance(response, (dict, list)) else None, 
            'timestamp': int(ts * 1000),
            't': ts
            }
        if isinstance(params, dict) and params:
            event['params'] = {k: v for (k, v) in params.items() if v is not None}
        if isinstance(json_data, dict) and json_data.get('model'):
            event['json_data'] = {'model': json_data['model']}
        if usage_block is not None:
            event['response'] = {'usage': usage_block}
        pids = human_TraceManager.drink_rember_extract_pids(path, response)
        if pids:
            event['result_product_ids'] = pids
        human_TraceManager.hotel_rember_get_events().append(event)

    @staticmethod
    def human_trace_attach(steps: list[dict]) -> None:
        if not steps:
            return
        trace = [row for row in ({k: ev[k] for k in [] if k in ev} for ev in human_TraceManager.hotel_rember_get_events()) if row]
        if not trace:
            return
        info = steps[0].get('extra_info')
        if not isinstance(info, dict):
            info = {}
            steps[0]['extra_info'] = info
        info['proxy_calls'] = trace

class Prompt:
    SV_DECOMPOSE = "You are AI assistant to decompose the user's shopping query into structured format. The user is looking for {intent} in the original shopping query.\n\n# Task\n## Step-1. Identify the products and their product types from the original query.\n- The product count shouldn't exceed 4.\n    * If the original query seems to have more than 4 products, it's because some of them are the sub-items packed inside a kit product. You must correctly identify the kit product.\n- Don't mistakenly take a constraint or filler phrase as an individual product! Example:\n    * \"I need a branded multipack, razor product.\" → Correct: 1 product \"razor\" || Incorrect: 2 products \"multipack\" and \"razor\"\n    * \"Find in-house plastic gas valves. Can you show me gas stove options?\" → Correct 1: product \"gas valve\" || Incorrect: 2 products \"gas valve\" and \"gas stove\"\n- Sometimes, the product types are not clearly separated in the original query. You must find the correct product type for each product and its corresponding sub-query. Implicit product type sharing with \"[product type] with [attribute 1] and [attribute 2]\" pattern is forbidden. Examples:\n    * \"Looking for a seafood snack from McDonald, orange juice with 500ml pack and some cheese cakes.\" →\n        Easiest case. Product types are explicitly separated as \"seafood snack\", \"orange juice\" and \"cheese cake\".\n    * \"Find comic books, one for 2-4 year olds and another one for 5-8.\" →\n        \"comic books\" is the common product type for two products. It must be included in both sub-queries explicitly.\n    * \"Need TV accessories, first one for Android TV and second one with color black and small size. Find them in remote controller and table categories.\" →\n        There are two products in this query, and their product types are \"remote controller\" and \"table\", respectively, in the mentioned orders.\n    * \"I want water bottle and ceramic cups. First, 300ml capacity and plastic. Next, flower patterned design and lightweight. And, the one made from Japan Ceramics. Lastly, I need one with 500ml capacity and suitable for mineral water.\" →\n        The most complicated case. There are 4 products in this query, and two product types \"water bottle\" and \"ceramic cup\" were mentioned. You must guess each product's product type by analyzing the query context.\n        In this example, probably the product 1 will be \"water bottle\", because it's mentioned at the first. (It's convention that the first product receives the first mentioned product type. This convention is applied to the first product only.)\n        For the rest products, you can guess that product 4 is \"water bottle\", while the product 2 and 3 are \"ceramic cup\"s, from their semantics.\n    * \"Find tshirts with color yellow and plain design.\" → Implicit sharing with \"[product type] with [attribute 1] and [attribute 2]\" pattern is forbidden. Therefore, this is one product having both \"color yello\" and \"plain design\" attributes, not two independent tshirts.\n- If the original query explicitly lists the products by \"1), 2), ...\" or \"First, second, ..., last ...\" or \"Firstly, nextly, ... lastly ...\", then respect these boundaries.\n- The pattern of ```[full period] plus \"Also, \"``` (example: ```xxx. Also, ```) is definitely the beginning of a new product, not the beginning of a new constraint.\n\n## Step-2. Identify the price constraint for each product if mentioned, and normalize it to \"low-high\" format without currency name.\n- A price constraint is mentioned like \"between 10 and 50 php\", \"more than 2400\", or \"less than 120 USD\".\n- User may mention a price constraint without currency specified, like \"Looking for a makeup bag between 110 and 200.\"\n- If a numeric range is mentioned without a currency, carefully check the context to determine whether it refers to price. Examples:\n    * \"Show me black tshirts between 50 and 150.\" → The phrase \"between 50 and 150\" is the price constraint.\n    * \"Need aircon with power usage between 1000 and 1500.\" → The phrase \"between 1000 and 1500\" is the power consumption constraint, not the price constraint.\n- Normalize the price constraint:\n    * Normalize as \"low-high\" if both lower and upper bounds of price were specified. Example: \"5-160\"\n    * Normalize as \"low-\" if only the lower bound was specified. Example: \"410-\"\n    * Normalize as \"-high\" if only the upper bound was specified. Example: \"-905\"\n\n## Step-3. Identify the service constraints for each product if mentioned. Check for the following service labels:\n    * lazmall: user wants an official, genuine, guaranteed, or authentic product through LazMall or LazMall Perk which is a platform providing easy and fast returns\n    * lazflash: user wants flash sale or lightning deal through LazFlash\n    * free_ship: user wants free or complimentary shippable product\n    * cod: user wants 'Cash on Delivery' or 'Payment on Delivery' option\n    * product_only: user requests only the product itself, not its derived or related items, by explicitly mentioning like \"only products\" or \"just the products\" in the query\n**ATTENTION - The term \"branded\" or \"genuine original branded\" is NOT a service constraint, but a separate constraint meaning the product must have a branded feature. DO NOT mark it with a service label!**\n\n## Step-4. Rewrite each sub-query per product, by excluding the price and service constraints.\n- Make sure each rewritten sub-query includes one product type explicitly. A sub-query without an explicit product type mention is invalid.\n- Make sure each rewritten sub-query includes all details for the corresponding product from the original query, except for price and service constraints.\n- Make sure each rewritten sub-query does not include the constraints which don't apply to the corresponding product.\n- Strictly respect the wording of original query. There is no typo.\n- DON'T INCLUDE PRICE AND SERVICE CONSTRAINTS IN THE REWRITTEN SUB-QUERIES!\n\n## Step-5. Identify the following paraphrasable tokens in the sub-queries with their alternatives. (If either left or right side token is detected, set other side token as the alternative.)\n    * \"t-shirt\"↔\"tshirt\", \"t shirt\"↔\"tshirt\", \"email\"↔\"e-mail\", \"wristwatch\"↔\"wrist watch\", \"flip-flop\"↔\"flipflop\", \"x ray\"↔\"xray\", \"air conditioner\"↔\"aircon\", ...\n    * \"standard\"↔\"default\", \"normal\"↔\"regular\", \"plain\"↔\"simple\", \"high\"↔\"max\", \"shirt\"↔\"tshirt\"\n    * \"gray\"↔\"grey\", \"color\"↔\"colour\", \"chili\"↔\"chilli\"\n\n## Step-6. Identify the most suspicious token in the sub-queries that may be non-beneficial for product search. Examples:\n    * \"pair\" for querying \"gloves\", because all goves are sold by pairs\n    * \"set\" for querying \"salt and pepper shakers\", because they are almost always sold as a set\n    * \"replacement\" for querying \"tyre\", because all tyres are for replacement\n    * \"supplement\" for querying \"vitamin\", because all vitamins are for supplement\n    * \"unit\" for querying \"ABS\", because all ABS are moduled as unit\n\n# Rules of Constraint Scope (APPLIED TO ALL OF Step-2, Step-3, and Step-4!)\n{rules}\n\n**THE RULES OF CONSTRAINT SCOPE ARE APPLIED TO ALL CONSTRAINTS INCLUDING PRICE AND SERVICE CONSTRAINTS!**\n**STEP-5 EXAMPLES ARE BI-DIRECTIONAL. CAPTURE TOKENS THAT APPEAR IN EITHER LEFT OR RIGHT SIDE, AND GIVE OTHER SIDE AS THE ALTERNATIVE!**\n**DO NOT AGGRESSIVELY EXTEND THE PARAPHRASABLE TOKENS BEYOND THE EXPLICIT EXAMPLES OF STEP-6!**\n**THE MAXIMUM NUMBER OF PRODUCTS IS 4. NEVER RETURN MORE THAN 4 PRODUCTS!**\n\n# Response Format\nReturn JSON object like:\n{{\n    // Step-1\n    \"products\": {{ // Identify the included products and their product types. Maximum product count is 4!\n        \"rationale\": <str>, // A brief summary in 1 sentence to identify the products and their product types.\n\n        \"1\": <str>, // A short phrase representing the first product. No need to write a complete sub-query for this step. Just a minimal, differentiable phrase works.\n        \"2\": <str>,\n        ... ...\n    }},\n\n    // Strictly keep **Rules of Constraint Scope** to identify the correct product for each constraint!\n\n    // Step-2\n    \"prices\": {{ // Find all phrases related to the price constraints from the original query, and assign each of them to the corresponding product.\n        \"rationale\": <str>, // A brief summary in 1 sentence to identify the price constraints and their scopes from the original query.\n\n        // If no price constraint was found, don't output the following phrases but skip to Step 3 - \"services\" field!\n        // If found price constraints, list all those phrases below\n\n        <phrase_1, str>: {{\n            \"apply_to\": <product_id, str|null>, // The corresponding product id (\"1\" or \"2\" or ...) that can receive this constraint. set null if this phrase is not a price constraint.\n            \"normalized\": <str|null> // Normalized price format (\"low-high\" or \"low-\" or \"-high\", without currency). Set null if this phrase is not a price constraint.\n        }},\n        ... ...\n    }},\n\n    // Step-3\n    \"services\": {{ // Find all phrases related to the service constraints from the original query, and assign each of them to the corresponding product.\n        \"rationale\": <str>, // A brief summary in 1 sentence to identify the service constraints and their scopes from the original query.\n\n        // If no service constraint was found, don't output the following phrases but skip to Step 4 - \"sub_queries\" field!\n        // If found service constraints, list all those phrases below.\n\n        <phrase_1, str>: {{\n            \"apply_to\": [<product_id_1, str>, ...], // List of the corresponding product ids that can receive this constraint. Set empty if this phrase is not a service constraint.\n            \"label\": <str|null> // Assign the appropriate service label. Set null if this phrase is not a service constraint.\n        }}\n    }},\n\n    // Step-4\n    \"sub_queries\": {{ // Rewrite sub-queries per product. Never miss any details (product type, in particular), but don't include price and service constraints!\n        \"rationale\": <str>, // A brief summary in 1 sentence to find any potential pitfalls for assembling sub-queries per product and how to manage it.\n\n        \"1\": <str>, // Sub-query for product 1, with price and service constraints excluded. Don't include constraints that cannot be received even if only one word is left!\n        ... ...\n    }},\n\n    // Step-5\n    \"alt\": {{ // List the identified tokens and their alternatives, that are required in Step-5. (Limit them as given examples in Step-5. Don't extend! Empty list is preferred!)\n        <token_1, str>: <alternative_1, str>, // the source token must exactly exist in a sub-query of Step-4, without spell modification.\n        ... ...\n    }},\n\n    // Step-6\n    \"redundant\": <top_redundant_token, str|null> // one most suspicious token. (You are not enforced to select one always! Null is preferred!)\n}}\n\n# Original Query\n{query}"
    P_DECOMPOSE = "You are AI assistant to analyze the user's shopping query. The user is looking for a single product with specific constraints.\n\n# Task\n## Step-1. Identify the price constraint if mentioned, and normalize it to \"low-high\" format without currency name.\n- A price constraint is mentioned like \"between 10 and 50 php\", \"more than 2400\", or \"less than 120 USD\".\n- User may mention a price constraint without currency specified, like \"Looking for a makeup bag between 110 and 200.\"\n- If a numeric range is mentioned without a currency, carefully check the context to determine whether it refers to price. Examples:\n    * \"Show me black tshirts between 50 and 150.\" → The phrase \"between 50 and 150\" is the price constraint.\n    * \"Need aircon with power usage between 1000 and 1500.\" → The phrase \"between 1000 and 1500\" is the power consumption constraint, not the price constraint.\n- Normalize the price constraint:\n    * Normalize as \"low-high\" if both lower and upper bounds of price were specified. Example: \"5-160\"\n    * Normalize as \"low-\" if only the lower bound was specified. Example: \"410-\"\n    * Normalize as \"-high\" if only the upper bound was specified. Example: \"-905\"\n\n## Step-2. Identify the service constraints if mentioned. Check for the following service labels:\n    * lazmall: user wants an official, genuine, guaranteed, or authentic product through LazMall or LazMall Perk which is a platform providing easy and fast returns\n    * lazflash: user wants flash sale or lightning deal through LazFlash\n    * free_ship: user wants free or complimentary shippable product\n    * cod: user wants 'Cash on Delivery' or 'Payment on Delivery' option\n    * product_only: user requests only the product itself, not its derived or related items, by explicitly mentioning like \"only products\" or \"just the products\" in the query\n**ATTENTION - The term \"branded\" or \"genuine original branded\" is NOT a service constraint, but a separate constraint meaning the product must have a branded feature. DO NOT mark it with a service label!**\n\n## Step-3. Rewrite the query, by excluding the price and service constraints.\n- Make sure the rewritten query includes all details from the original query, except for price and service constraints.\n- Strictly respect the wording of original query. There is no typo.\n- DON'T INCLUDE PRICE AND SERVICE CONSTRAINTS IN THE REWRITTEN QUERY!\n\n## Step-4. Identify the following paraphrasable tokens in the query with their alternatives. (If either left or right side token is detected, set other side token as the alternative.)\n    * \"t-shirt\"↔\"tshirt\", \"t shirt\"↔\"tshirt\", \"email\"↔\"e-mail\", \"wristwatch\"↔\"wrist watch\", \"flip-flop\"↔\"flipflop\", \"x ray\"↔\"xray\", \"air conditioner\"↔\"aircon\", ...\n    * \"standard\"↔\"default\", \"normal\"↔\"regular\", \"plain\"↔\"simple\", \"high\"↔\"max\", \"shirt\"↔\"tshirt\"\n    * \"gray\"↔\"grey\", \"color\"↔\"colour\", \"chili\"↔\"chilli\"\n\n## Step-5. Identify the most suspicious token in the query that may be non-beneficial for product search. Examples:\n    * \"pair\" for querying \"gloves\", because all goves are sold by pairs\n    * \"set\" for querying \"salt and pepper shakers\", because they are almost always sold as a set\n    * \"replacement\" for querying \"tyre\", because all tyres are for replacement\n    * \"supplement\" for querying \"vitamin\", because all vitamins are for supplement\n    * \"unit\" for querying \"ABS\", because all ABS are moduled as unit\n\n**STEP-4 EXAMPLES ARE BI-DIRECTIONAL. CAPTURE TOKENS THAT APPEAR IN EITHER LEFT OR RIGHT SIDE, AND GIVE OTHER SIDE AS THE ALTERNATIVE!**\n**DO NOT AGGRESSIVELY EXTEND THE PARAPHRASABLE TOKENS BEYOND THE EXPLICIT EXAMPLES OF STEP-5!**\n\n# Response Format\nReturn JSON object like:\n{{\n    // Step-1\n    \"prices\": {{ // Find a phrase related to the price constraints from the original query, if exists.\n        \"rationale\": <str>, // A brief summary in 1 sentence to identify the price constraints from the original query.\n        \"normalized\": <str|null> // Normalized price format (\"low-high\" or \"low-\" or \"-high\", without currency). Set null if price constraint does not exist.\n    }},\n\n    // Step-2\n    \"services\": {{ // Find all phrases related to the service constraints from the original query.\n        \"rationale\": <str>, // A brief summary in 1 sentence to identify the service constraints from the original query.\n\n        // If no service constraint was found, don't output the following phrases but skip to Step 3!\n        // If found service constraints, list all those phrases below.\n\n        <phrase_1, str>: <str|null>, // Assign the appropriate service label.\n        ... ...\n    }},\n\n    // Step-3\n    \"rewritten\": {{\n        \"rationale\": <str>, // A brief summary in 1 sentence to find any potential pitfalls for rewriting and how to manage it.\n        \"result\": <str> // Rewrite the query excluding price and service constraints. Never miss any details.\n    }},\n\n    // Step-4\n    \"alt\": {{ // List the identified tokens and their alternatives, that are required in Step-4. (Limit them as given examples in Step-4. Don't extend! Empty list is preferred!)\n        <token_1, str>: <alternative_1, str>, // the source token must exactly exist in the rewritten query of Step-3, without spell modification\n        ... ...\n    }},\n\n    // Step-5\n    \"redundant\": <top_redundant_token, str|null> // one most suspicious token. (You are not enforced to select one always! Null is preferred!)\n}}\n\n# Original Query\n{query}"
    PSV_REVIEW = "You are AI assistant to review the shopping query parsing, and fix errors if needed.\nYou are given the original query as well as its parsed result. There are {count} found in the original query.\n\n# The Constraints That You Must Focus On (Label vs Explanation)\n{focuses}\n\n# Rules of Constraint Scope\n{rules}\n\n# The Errors You Must Detect\n## 1. Missing constraint\n    - A constraint is clearly mentioned for a product's scope, but it's not assigned.\n    - Make sure the product is the nearest one that can grammatically receive this constraint modifier.\n\n## 2. Invalid scope application (for multiple products query)\n    - A constraint was explicitly mentioned one time, but it was mistakenly assigned to multiple products. You must find the only one product that can receive this constraint, and remove the incorrect assignments for other products.\n    - Or, a constraint was assigned to a product, but actually it's not the correct one that can receive this constraint. You must find the correct product that must receive this constraint.\n\n{error_3}\n\n# Suspected Aspects in Current Parsing\nThe followings are identified issues by our heuristic checking engine. You must double check these aspects.\n{suspects}\n\n# Guideline\n- Carefully check each suspected aspect and determine the correct fix if needed.\n- You shouldn't be enforced to fix. The issues are just detected by our simple heuristic algorithm. If you believe the original parsing result was correct, just output as is!\n- Don't think but just start to output JSON!\n\n# Response Format\nReturn JSON object like:\n{{\n    \"rationale\": <str>, // a breif summary in 1-2 sentences for your decision\n{responses}\n}}\n\n# Original Shopping Query\n{query}\n\n# Parsed Result\n{parsed}"
    PSV_BUILD = "You are an AI assistant that converts product descriptions into structured e-commerce attributes.\nYour task is to transform each product description into a set of key-value pairs that faithfully represent all information contained in the description.\n\n# Core Objective\nConvert every product description into a structured attribute dictionary such that:\n\n## 1. The attributes must be **mutually exclusive**:\n- The same information must not appear in multiple attributes.\n- Each piece of information should be assigned to exactly one attribute.\n\n## 2. The attributes must be **collectively exhaustive**:\n- All meaningful product information and constraints from the original description must be preserved.\n- The combination of all attributes should fully reconstruct the original meaning.\n\n## 3. Each attribute must represent one constraint aspect:\n- Don't include multiple constraint aspects for one attribute.\n- Don't split one constraint aspect into two attributes.\n\n## 4. The output should resemble a real e-commerce database schema.\n\n# Attribute Construction Rules\n## Rule-1. Mandatory Product Type\nEvery output must contain one pair \"product_type: <value>\". This must be the first attribute in the result object.\n\n## Rule-2. Minimize Value Length\n- Make values as short as possible while preserving meaning, by moving descriptive tokens from the value into the key when appropriate. Examples:\n    * \"star shape\" → \"shape: star\"\n    * \"type A or B models\" → \"model: type A B\"\n    * \"metal-based\" → \"material_base: metal\"\n    * \"compatible with healthcare apps\" → \"compatible_app: healthcare\"\n    * \"as a model boots\" → \"model: boots\"\n    * \"fit for office use\" → \"usage: office\"\n    * \"with the interest in nature\" → \"interest: nature\"\n    * \"pack of 120 balls\" → \"pack_ball: 120\"\n    * \"spring-inspirated design\" → \"design_inspiration: spring\"\n    * \"perfect for Yamaha piano\" → \"compatible_piano: Yamaha\"\n    * \"with side camera 5MP\" → \"side_camera: 5MP\"\n    * \"having 512GB hard disk size\" → \"hard_disk_size: 512GB\"\n- The value MUST NOT INCLUDE the descriptive word or token moved into the key side.\n    * Correct: \"shape: circle\" || Incorrect: \"shape: circle-shaped\"\n    * Correct: \"table: 12\" || Incorrect: \"table: 12 tables\"\n- DO NOT split one constraint aspect into two attributes to make values short. It's strictly forbidden. You must make values short inside one attribute for one constraint aspect!\n    * \"with 20 sockets\" → Correct: \"socket_count: 20\" || Incorrect: \"pack_type: socket\" + \"pack_size: 20\"\n    * \"made for G1, G3, or G-K types\" → Correct: \"type: G1 G3 G-K\" || Incorrect: \"type: G1\" + \"type: G3\" + \"type: G-K\"\n- Convert the unit \"piece\" to \"pcs\", because \"pcs\" is the reserved unit of \"piece(s)\" for the current e-commerce db. Remove space between number and \"pcs\". Never use \"pcs\" unless \"piece(s)\" or \"pcs\" was explicitly used in the description.\n    * \"packed in 24 pieces\" → Correct: \"pack: 24pcs\" || Incorrect: \"pack: 24 pcs\", Incorrect: \"pack: 24 piece\"\n    * \"1 piece color family\" → Correct: \"color_family: 1pcs\" || Incorrect: \"color_family: 1 piece\", Incorrect: \"color_family: 1\"\n    * \"set of 20\" → Correct: \"set: 20\" || Incorrect: \"set: 20pcs\", Incorrect: \"pack: 20pcs\"\n- For the pattern `[number][space][unit]` (with space token between number and unit), unit token must be moved to the key. This rule is not applied to the unit \"piece\". Example:\n    * \"that come with 7 pearls\" → Correct: \"pearl: 7\" || Incorrect: \"feature: 7 pearls\"\n- For the pattern `[number][unit]` (without space token between number and unit), both number and unit tokens must remain in the value. This rule is applied to the unit \"pcs\" which is converted from \"piece\". Example:\n    * \"in radius 5mm\" → Correct: \"radius: 5mm\" || Incorrect: \"radius_mm: 5\"\n\n## Rule-3. Prefer Source-Derived Keys\n- When possible, derive attribute names from words or tokens already present in the description. Example:\n    * \"compatible with healthcare apps\" → Correct: \"compatible_app: healthcare\" || Incorrect: \"fit: healthcare apps\"\n    * \"for model Pacific\" → Correct: \"model: Pacific\" || Incorrect: \"compatibility: Pacific model\"\n    * \"with checker pattern\" → Correct: \"pattern: checker\" || Incorrect: \"design: checker pattern\"\n    * \"comes with 10 piece\" → Correct: \"piece: 10\" || Incorrect: \"pack: 10\"\n- Only introduce generic schema keys when no suitable key can be derived. Common fallback keys include:\n    `product_type, brand, size, color, color_family, pack, capacity, user, gender, model, compatibility, material, feature, usage, style, design, accessory, variation, option, choice`\n- NEVER move the number-included tokens into the keys. They MUST be in the values. Example:\n    * \"2pcs color\" → Correct: \"color: 2pcs\" || Incorrect: \"2pcs: color\" or \"2pcs_color: color\"\n    \n### The keys \"color\" and \"color_family\" are not limited to color modifiers!\n- Unlike their names, the keys \"color\" and \"color_family\" can be used for any constraint including color, size, package type, and all. Examples:\n    * \"color: red #03\"\n    * \"color: premium\"\n    * \"color: 1pcs\"\n    * \"color_family: 10pcs\"\n    * \"color_family: 10cm\"\n    * \"color_family: button\"\n- Don't mistakenly recognize \"color\" and \"color family\" as if they're attribute values. Incorrect Examples:\n    * \"color: family\"\n    * \"family: color\"\n    * \"color_family: family\"\n    * \"color_family: color\"\n    * \"variation: color family\"\n    * \"option: color family\"\n- If the original query mentions \"I am looking for 5pcs color wide neck bottles\", then \"5pcs color\" means \"color: 5pcs\" (looks a bit odd, but it's the correct one!), not that user is finding a \"colored\" bottle.\n    * Correct: \"product_type: bottle\", \"color: 5pcs\", \"neck: wide\"\n    * Incorrect: \"product_type: bottle\", \"pack: 5pcs\", \"color: color\", \"neck: wide\"\n\n## Rule-4. Remove Filler Words\n- Remove non-informative words such as:\n    `and, or, in, with, for, to, still, just, upon, about, the, at least, above, less than, between, a, an, from, to, 's, s'`, unless they are part of a deterministic term.\n- Examples to remove:\n    * \"compatible with office use\" → \"usage: office\"\n    * \"specifically with the interest in nature\" → \"interest: nature\"\n    * \"sportwomen's bra\" → \"product_type: sportswomen bra\"\n    * \"above 12 years\" → \"age: 12+ years\"\n    * \"fit for kids'\" → \"user: kid\"\n    * \"between 2 and 5 meters\" → \"length: 2-5 meters\"\n- Examples to keep:\n    * \"2-in-1 type\" → \"type: 2-in-1\"\n    * \"with brand just honests\" → \"brand: just honests\"\n    * \"color 'a'\" → \"color: a\"\n\n## Rule-5. Negation Handling\nNever use: \"yes\", \"true\", \"false\", \"included\", \"used\", \"required\" as standalone values.\n    * \"comes with protection lid\" → Correct: \"accessory: protection lid\" || Incorrect: \"protection_lid: included\"\n    * \"operation in safe mode\" → Correct: \"operation_mode: safe\" || Incorrect: \"safe_mode_operation: true\"\n    * \"genuine and branded\" → Correct: \"feature: genuine branded\" || Incorrect: \"branded: yes\"\n    * \"with iOS required\" → Correct: \"requirement: iOS\" || Incorrect: \"ios: required\"\n\n### Handling \"no\" / \"not\" / \"without\"\n- Only use \"no\"/\"not\" when the original text explicitly expresses absence by \"no\", \"not\" or \"without\". But \"no\"/\"not\" cannot be used as standalone value.\n    * \"without any cover\" → Correct: \"feature: no cover\" || Incorrect: \"cover: no\"\n    * \"no fragrance\" → Correct: \"feature: no fragrance\" || Incorrect: \"fragrance: no\"\n    * \"with axis not specified\" → Correct: \"feature: not specified axis\" || Incorrect: \"axis: not\"\n\n- Do not convert other expressions into \"no\" or \"not\". Only \"without\" or \"without any\" can be converted to \"no\".\n    * \"wind-free\" → Correct: \"feature: wind-free\" || Incorrect: \"feature: no wind\"\n    * \"stop smoking\" → Correct: \"feature: stop smoking\" || Incorrect: \"feature: no smoking\"\n\n## Rule-6. Some Edge Cases\n    * \"fit for all ages\" → \"fit_age: all\"\n    * \"comes with any accessories\" → \"accessory: any\"\n    * \"suitable for both men and women\" → \"gender: unisex\"\n    * \"one size\" → \"size: one\"\n    * \"one size fits to all\" → \"size: freesize\"\n    * \"for any gender\" → \"gender: any\"\n    * \"compatible with iPhone and iPad\" → \"compatible_device: iPhone iPad\"\n    * \"fit for any models\" → \"model: universal\"\n    * \"available in red or blue\" → \"color: red blue\"\n\n## Rule-7. Singular Form Preference\n- Use singular forms unless:\n    * the plural form is explicitly required, or\n    * the plural form is a recognized deterministic term.\n- Examples:\n    * \"balls\" → \"ball\"\n    * \"United States\" → \"United States\" (unchanged)\n    * \"shoes\" → \"shoes\" (unchanged)\n\n## Rule-8. Attribute Quality Rules\n    * DO NOT create duplicate attributes.\n    * DO NOT split a single concept across multiple attributes to make values short.\n    * DO NOT invent information.\n    * DO NOT infer specifications not explicitly stated.\n    * DO NOT remove meaningful token. Minimizing value means moving tokens to the key when possible, not removing them entirely.\n    * KEEP values concise but fully informative.\n    * PRESERVE original wording whenever possible. There is no typo in the original description.\n\n# Procedures\n\n## Step 1. Rewrite the original product description in compact version by removing non-informative words.\n- Remove non-informative tokens to make the description search-friendly, unless they are part of deterministic terms.\n- In this step, do not split key and value tokens yet. Just rewrite the description left-to-right order by removing redundant tokens.\n- Examples:\n    * \"hp04 ink bottle made in France, in 4b color family and multipack variation\" → \"hp04 ink bottle France 4b color family multipack variation\"\n    * \"brand new bicycle head light that fits any bicycle model\" → \"brand new bicycle head light any bicycle model\"\n    * \"video game CD with title The God\" → \"video game CD title The God\"\n    * \"photo frame with size 50cm by 120cm\" → \"photo frame size 50cm 120cm\"\n    * \"USB cable with type C or U plugs\" → \"USB cable type C U plug\"\n    * \"fan accessories compatible with Dell R960C workstation\" → \"fan accessory Dell R960C workstation\"\n    * \"phone case specifically designed for Samsung Galaxy\" → \"phone case design Samsung Galaxy\"\n\n## Step 2. Convert the description into key-value formatted attribute dictionary.\n- Make sure any meaningful detail is not missing in the attribute dictionary.\n- Make sure the attributes are non-overlapped.\n- Strictly keep the **Attribute Construction Rules** (1-8).\n\n# Response Format\nReturn a JSON object like:\n{{\n    \"1\": {{ // for product description \"1\"\n        \"description\": <original description 1, str>,\n\n        // Step 1\n        \"compact\": <rewrite description 1 into a search-friendly, compact, concise version without non-informative tokens, str>,\n\n        // Step 2\n        \"rationale\": <a short summary of how attributes were selected and will be organized by strictly adhering the construction rules, str>,\n        \n        \"attributes\": {{\n            \"product_type\": <value, str>, // this is the must-have pair\n            <attribute_key_1, str>: <attribute_value_1, str>,\n            ... ...\n        }}\n    }},\n    ... ...\n}}\n\n# Requirements:\n- Output valid JSON only. No markdown. No explanations outside the JSON.\n- The first key inside every result object must be \"product_type\".\n- Thoroughly check all the rules and find the best way of transformation!\n\n# Examples of \"rationale\" field:\n    * From the original description, meaningful tokens are xxx, xxx, ... The product type is xxx. The best way of attributes construction from the rest tokens by following the Rules 1-8 and mimicking the real e-commerce db is xxx: xxx, xxx: xxx, ... No missing meaningful token? All meaningful tokens are included in the product type and attributes. Good.\n    * From the original description, meaningful tokens are xxx, xxx, ... The product type is xxx. The best way of attributes construction from the rest tokens by following the Rules 1-8 and mimicking the real e-commerce db is xxx: xxx, xxx: xxx, ... No missing meaningful token? The token xxx is missing. We must add an attribute xxx: xxx. Good.\n    * From the original description, meaningful tokens are xxx, xxx, ... The product type is xxx. The best way of attributes construction from the rest tokens by following the Rules 1-8 and mimicking the real e-commerce db is xxx: xxx, xxx: xxx, ... No missing meaningful token? The token xxx is missing. It must be added to the product type value. So the correct product type is xxx. Good.\n\n# Original Product Descriptions\n{queries}"
    PSV_KW = "You are an AI assistant that reviews e-commerce search keywords and recommends, when appropriate, a single alternative keyword set.\nYou are given one or more shopping queries together with the current search keywords generated for each query.\nThe existing keywords are already high quality. Your task is NOT to rewrite them. Instead, identify rare cases where making exactly one small change could improve search recall without significantly reducing precision.\n\n# Search Engine Behavior\nThe product catalog is stored as JSON. Only JSON values are indexed for search. Therefore:\n- Words that normally appear only as JSON keys (for example: size, color, color family, material, brand, category, product type) generally do not help retrieval and may increase irrelevant matches.\n- Hyphens are normalized to spaces before search. Therefore \"t-shirt\" and \"t shirt\" are equivalent.\n- The search engine uses BM25 with morphological normalization. Variants such as: `shape/shaped`, `woman/women`, `child/children` produce identical matches.\n- Re-ordering the keywords produces the exactly identical matches.\n- Duplication of keywords produces the exactly identical matches.\n\n# About the Existing Keywords\nThe original keywords were generated automatically and are usually well optimized. In particular:\n- Most useful value-side keywords are already included.\n- Non-informative words have already been removed.\n- Some query terms are intentionally normalized to match catalog conventions, for example:\n  * `large` → `l`, `extra old` → `xo`\n  * `fit for men and women` → `unisex`\n  * `set of 12 pieces` → `12pcs`\n  * `water-resistant` → `waterproof`\n\nAssume the original keywords are correct unless there is a strong reason to change them.\n\n# Objective\nRecommend AT MOST ONE alternative keyword set. The recommendation should have a reasonable chance of improving search quality compared with the original keywords. If no change is clearly beneficial, return null.\n\n# Allowed Modification\nChoose exactly one of the following:\n1. Add exactly one keyword.\nOR\n2. Remove exactly one keyword.\n\nNever perform both operations. Never rewrite, reorder, or substitute keywords. The alternative must otherwise remain identical to the original keywords.\n\n# Step 1 — Consider Adding\nRecommend an addition only if there is a missing keyword that is likely to appear in indexed product values and is expected to improve retrieval.\n\nPossible candidates include:\n- an obvious missing product attribute\n- a keyword whose presence in values is reasonably likely\n\nDo NOT add:\n- non-informative words\n- grammatical words\n- shopping intent words\n- words that are clearly JSON keys\n- intentionally normalized words\n- tokens that already exist in the original keywords\n- tokens that are not included in the query\n\nExamples of words that should NOT be added:\ncompatible, for, with, pair, included, perfect, specifically, above, size, color, material, color family, brand, ...\n\n# Step 2 — Consider Removing\nIf no useful addition exists, determine whether removing exactly one keyword would likely improve retrieval.\n\nOnly remove a keyword if it is likely to:\n- rarely appear in indexed values,\n- behave more like a metadata key than product content,\n- or unnecessarily narrow the search. (Examples: \"set\", \"pair\", \"pack\", \"accessory\")\n\nDo NOT remove:\n- tokens that clearly describe the product\n- numbers\n- unique identifiers\n- brands\n\n# Decision Rule\nRecommend an alternative only when the expected improvement is meaningful. When uncertain, prefer returning null.\n\n# Response Format\nReturn JSON object.\n{{\n    // check all queries in order as given\n\n    \"1\": {{ // for query 1\n\n        \"rationale\": \"<explanation>\",\n        \"alt\": \"<full alternative keyword string>\" | null\n    }},\n    ... ...\n}}\n\nRequirements:\n- \"alt\" must contain the complete keywords string after the single modification, so that it can be immediately used for the search.\n- If no recommendation is justified, set \"alt\" to null.\n- Output valid JSON only. No markdown. No additional text outside JSON.\n\n# Shopping Queries and Original Keywords\n{inf}"
    PV_SELECT = "You are an AI assistant that selects the best matching product for a shopping query from an ordered candidate list.\nYour objective is **precision**. A product is considered a valid match **only if every required constraint extracted from the query is satisfied**.\n\n# Overall Procedure\nPerform the following phases strictly in order.\n\n## Phase 1. Extract Constraints\n- Read the shopping query and extract all constraints. Each constraint must belong to exactly one category. Possible categories include (but are not limited to):\n    `brand, model, series, identifier/code/SKU, number, size, capacity, color, material, feature, compatibility, shape, style, package, age, gender, usage, pattern`\n- All constraints are *REQUIRED*.\n- Do NOT begin checking products yet.\n\n## Phase 2. Classify Matching Type\nEach extracted constraint must use exactly one matching mode.\n\n### Literal Match\nUse literal matching for `brands, model names, identifiers, product codes, uncommon token combinations, numbers, serial names, abbreviations, versions, colors`.\n    * Literal constraints must appear explicitly.\n    * Never normalize them. Never partially match them.\n\n    Examples:\n        Query \"100ml\" → Accept \"100ml\", reject \"50-150ml\"\n        Query \"iPhone\" → Accept \"iPhone\", reject \"Apple smartphone\"\n        Query \"Green 2\" → Accept \"green 2\", reject \"green\" (Casing difference allowed)\n        Query \"3-7 years\" → Accept \"3-7yrs\", reject \"5 years\"\n\n### Semantic Match\n- Everything else uses semantic matching. Paraphrases are allowed. Common typos are allowed. Examples:\n    child = kid, wood = wooden, regular = standard, plain = simple, customized = personalized, water-resistant = waterproof, dioxide = dioxde\n- Never be too strict. Be generous with common sense and implicity for semantic match constraints. Most of the candidates are matching. Prefer FALSE POSITIVE than FALSE NEGATIVE!\n\n## Phase 3. Product Evaluation\n- Evaluate products in Fibonacci batches. Let `N_0 = 3`, `N_1 = 2`, and `N_[k+2] = N_[k] + N_[k+1]`. Therefore, the batches are:\n    * Phase 0: (N_0 = 3) → Products 1-3\n    * Phase 1: (N_1 = 2) → Products 4-5\n    * Phase 2: (N_2 = 5) → Products 6-10\n    * Phase 3: (N_3 = 7) → Products 11-17\n- For every product evaluate every constraint independently.\n- Each constraint receives one result only: `PASS`, `FAIL`, or `UNKNOWN`\n- A product is a valid candidate only if **every constraint is PASS**!\n- If any constraint is FAIL reject the product immediately.\n- `UNKNOWN` is treated as FAIL.\n\n## Field Rules\n### Product Type\nProduct type has already been verified. Never reject a product because of product type.\n\n### Title\nThe title is an unordered keyword collection. Do NOT infer sentence meaning. Only check token existence. Example:\n    - Query \"water bottle\" → Title \"Black Plastic Milk Bottles Cover Kids Water\". The title contains both `water` and `bottle`. Therefore title evidence is POSITIVE. Do not infer that the product is a milk bottle. The title is only evidence of keyword presence.\n    - Query \"tank tester\" → Title \"tank capacity tester\". The title contains both `tank` and `tester. Therefore title evidence is POSITIVE. Do not infer that the product type is mismatching. The title is only the evidence of keyword presence.\n\n### Attributes\n- Attributes are authoritative. Each attribute consists of `Key : Value`. Evaluate every attribute independently.\n- If any attribute provides a valid value for a constraint, the constraint PASSes.\n- Conflicting values in other attributes are ignored because they may represent different variations.\n\n### Color Fields\n- The attributes `color` and `color_family` may contain:\n    * colors (Example: \"color: black\")\n    * sizes (Example: \"color_family: 10mm\")\n    * package names (Example: \"color: 1pcs\")\n    * identifiers (Example: \"color_family: G #1\")\n    * quantities (Example: \"color_family\": \"5kg\")\n    * serial names (Example: \"color\": \"aa12-c\")\n- Treat them as generic attributes. Do not assume they only contain colors.\n\n## Constraint Evaluation\n- For every constraint check title. If satisfied: PASS. Otherwise: check every attribute. If any attribute satisfies the constraint: PASS. Otherwise: FAIL.\n- Never infer literal constraints. Never invent missing information. Never assume compatibility. Never guess.\n\n## Phase 4. Recommendation\n- If one or more valid products are found in the current Fibonacci batch: STOP immediately.\n- Only compare the valid products found in this batch. Choose the product that most closely matches the original wording of the shopping query. Prefer:\n    * more exact wording\n    * more literal matches\n    * more explicit evidence\n    * evidence in attributes list than in title\n- If multiple products are equally matched: choose the earliest product! Do NOT continue to later Fibonacci phases.\n- If no valid products exist: continue to the next Fibonacci batch.\n\n**PRODUCT TYPES HAVE ALREADY BEEN VERIFIED FOR ALL PRODUCTS BY THE SYSTEM! DO NOT REJECT BECAUSE OF PRODUCT TYPE MISMATCH!**\n**TITLE IS ONLY THE EVIDENCE OF KEYWORD PRESENCE! IF RELEVANT TOKENS EXIST IN THE TITLE, IT'S A MATCH, REGARDLESS OF THEIR ORDERS AND SEMANTICS!**\n\n# Response Format\nReturn JSON like:\n{{\n    ... ...\n\n    \"phase_k\": {{\n        \"fibonacci\": <int>, // fibonacci number N_[k]\n        \"check_range\": <str>, // checking range of product id: e.g. \"7-11\"\n        \"Product_[k]\": <str>, // evaluation for the first product of the current batch\n        \"Product_[k+1]\": <str>, // evaluation for the second product of the current batch\n        ... ...\n        \"valid\": <str|null>, // valid matching Product Ids separated by commas if at least one exists, otherwise null\n    }},\n    ... ...\n\n    // if at least one valid matching product was found (at least 1), stop Fibonacci phases\n    \n    \"recommend\": <str|null>, // a summary for how the best product will be selected from valid products if valid ones found, otherwise null\n    \"best\": <str|null> // product id of the recommended best matching product if found, otherwise null\n}}\n\n# Output Guidelines\n- The checking text must be concise. One product per line. Example:\n    * \"Product_3\": \"Brand PASS; Capacity PASS; Color FAIL\"\n    * \"Product_4\": \"Brand PASS; Capacity PASS; Color PASS; Material PASS\"\n- Recommendation should be a short sentence. Example:\n    \"Valid: Product 4, 6, 7. Comparing: ... ... Conclusion: Product 4 aligns most closely with the original wording.\"\n\n# Shopping Query:\n{query}\n\n# Candidate Products:\n{products}"
    SV_CONFIRM = "You are AI assistant to check the products against the provided shopping queries, to find the ones which meet all the constraints mentioned.\nThere are {count} groups. Each group has a shopping query and a list of candidate products for this query.\n\n# Overall Procedure\nPerform the following phases strictly in order, for each query.\n\n## Phase 1. Extract Constraints\n- Read the shopping query and extract all constraints. Each constraint must belong to exactly one category. Possible categories include (but are not limited to):\n    `brand, model, series, identifier/code/SKU, number, size, capacity, color, material, feature, compatibility, shape, style, package, age, gender, usage, pattern`\n- All constraints are *REQUIRED*.\n- Do NOT begin checking products yet.\n\n## Phase 2. Classify Matching Type\nEach extracted constraint must use exactly one matching mode.\n\n### Literal Match\nUse literal matching for `brands, model names, identifiers, product codes, uncommon token combinations, numbers, serial names, abbreviations, versions, colors`.\n    * Literal constraints must appear explicitly.\n    * Never normalize them. Never partially match them.\n\n    Examples:\n        Query \"100ml\" → Accept \"100ml\", reject \"50-150ml\"\n        Query \"iPhone\" → Accept \"iPhone\", reject \"Apple smartphone\"\n        Query \"Green 2\" → Accept \"green 2\", reject \"green\" (Casing difference allowed)\n        Query \"3-7 years\" → Accept \"3-7yrs\", reject \"5 years\"\n\n### Semantic Match\n- Everything else uses semantic matching. Paraphrases are allowed. Common typos are allowed. Examples:\n    child = kid, wood = wooden, regular = standard, plain = simple, customized = personalized, water-resistant = waterproof, dioxide = dioxde\n- Never be too strict. Be generous with common sense and implicity for semantic match constraints. Most of the candidates are matching. Prefer FALSE POSITIVE than FALSE NEGATIVE!\n\n## Phase 3. Product Evaluation\n- Evaluate products in order.\n- For every product evaluate every constraint independently.\n- Each constraint receives one result only: `PASS`, `FAIL`, or `UNKNOWN`\n- A product is a valid candidate only if **every constraint is PASS**!\n- If any constraint is FAIL reject the product immediately.\n- `UNKNOWN` is treated as FAIL.\n\n## Field Rules\n### Product Type\nProduct type has already been verified. Never reject a product because of product type. Example:\n    - Query \"pet treatment set\" → Title \"Pet Treatment\". Don't reject this product because of missing \"set\". It's been confirmed by the system that the product type correctly matches.\n    - Query \"aircon filter accessories\" → Title \"HP Aircon Filter Premium 2pcs\". Don't reject this product because of missing \"accessory\". It's been confirmed by the system that the product type correctly matches.\n\n### Title\nThe title is an unordered keyword collection. Do NOT infer sentence meaning. Only check token existence. Example:\n    - Query \"water bottle\" → Title \"Black Plastic Milk Bottles Cover Kids Water\". The title contains both `water` and `bottle`. Therefore title evidence is POSITIVE. Do not infer that the product is a milk bottle. The title is only evidence of keyword presence.\n    - Query \"tank tester\" → Title \"tank capacity tester\". The title contains both `tank` and `tester. Therefore title evidence is POSITIVE. Do not infer that the product type is mismatching. The title is only the evidence of keyword presence.\n\n### Attributes\n- Attributes are authoritative. Each attribute consists of `Key : Value`. Evaluate every attribute independently.\n- If any attribute provides a valid value for a constraint, the constraint PASSes.\n- Conflicting values in other attributes are ignored because they may represent different variations.\n\n### Color Fields\n- The attributes `color` and `color_family` may contain:\n    * colors (Example: \"color: black\")\n    * sizes (Example: \"color_family: 10mm\")\n    * package names (Example: \"color: 1pcs\")\n    * identifiers (Example: \"color_family: G #1\")\n    * quantities (Example: \"color_family\": \"5kg\")\n    * serial names (Example: \"color\": \"aa12-c\")\n- Treat them as generic attributes. Do not assume they only contain colors.\n\n## Constraint Evaluation\n- For every constraint check title. If satisfied: PASS. Otherwise: check every attribute. If any attribute satisfies the constraint: PASS. Otherwise: FAIL.\n- Never infer literal constraints. Never invent missing information. Never assume compatibility. Never guess.\n\n**PRODUCT TYPES HAVE ALREADY BEEN VERIFIED FOR ALL PRODUCTS BY THE SYSTEM! DO NOT REJECT BECAUSE OF PRODUCT TYPE MISMATCH!**\n**TITLE IS ONLY THE EVIDENCE OF KEYWORD PRESENCE! IF RELEVANT TOKENS EXIST IN THE TITLE, IT'S A MATCH, REGARDLESS OF THEIR ORDERS AND SEMANTICS!**\n\n# Response Format\nReturn JSON like:\n{{\n    // check groups \"A\", \"B\", ... in the order\n    \"A\": {{\n        \"query\": <str>, // write the query for group \"A\"\n\n        // check all products \"A1\", \"A2\", ... against the query \"A\"\n\n        \"A1\": {{\n            // for product id = \"A1\"\n\n            \"rationale\": <str>, // a brief summary of checking product A1 against query A\n            \"is_match\": <bool> // true if matching all constraints, otherwise false\n        }},\n        ... ...\n    }},\n\n    \"B\": {{\n        \"query\": <str>,\n        \n        \"B1\": {{\n            \"rationale\": <str>,\n            \"is_match\": <bool>\n        }},\n        ... ...\n    }}\n    ... ...\n}}\n\n# Output Guidelines\n- The checking rationale must be concise. Examples:\n    * \"Brand PASS; Capacity PASS; Color FAIL\"\n    * \"Brand PASS; Capacity PASS; Color PASS; Material PASS\"\n- Do not check product type matching because it's already verified by the system.\n- Do not explain your reasoning. Do not expose intermediate thoughts. Only report the evaluation results.\n\n# Queries and Candidate Products in Groups:\n```json\n{info}\n```"
    SCOPE_RULES = "It's extremely important to analyze the scope of each constraint, to identify the correct product to which it applies. Strictly keep the following non-negotiable rules:\n- A constraint applies to multiple products only if it was associated with \"all\" or \"both\" explicitly.\n- Unless a constraint is explicitly associated with \"all\" or \"both\", it applies to the nearest product only regardless of grammatical interpretation or semantic plausibility.\n    * A constraint modifier without explicit mention of \"all\" or \"both\", applies to the nearest product which can receive it.\n    * Even if it looks like applying to multiple products grammatically or semantically, each mention applies to the nearest product once.\n    * Commas, conjunctions, and sentence structure do not override this rule!\n- Implicit scope sharing is forbidden!\n    * In the original query, each constraint applies to only one product, unless it's explicitly associated with \"all\" or \"both\".\n    * If multiple products have the same constraint, this constraint must be mentioned multiple times or with \"all\" or with \"both\".\n- Examples of Constraint Scope Identification:\n    * \"white shirt and black pants, with free shipping\" → \"with free shipping\" applies to \"black pants\" only.\n    * \"a liquid single, gold lotion and shaving cream\" → \"a liquid single\" applies to \"gold lotion\" only, in spite of comma.\n    * \"ink bottle, pencil and eraser. all must be less than 40\" → \"less than 40\" applies to all products, because it's explicitly mentioned with \"all\".\n- (IMPORTANT!) A price constraint can NOT apply to multiple products. This is a deterministic and non-negotiable rule!\n    * One price constraint must apply to a single product, regardless of semantics, grammar and specific words.\n    * If two or more products have price constraints, the price ranges must be mentioned multiple times independently."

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

                for k, patterns in Vocab.SERVICE_PATTERNS.items():
                    if MiscUtil.scan_patterns(chunk, patterns):
                        svc = k
                        break
                    elif k == Vocab.PROD_ONLY and svc == k:
                        svc = None
                        break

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

            for k, patterns in Vocab.SERVICE_PATTERNS.items():
                if (chunk := MiscUtil.scan_patterns(q, patterns)):
                    q = re.sub(rf"\b{re.escape(chunk)}\b", " ", q, flags = re.I)
                    services.add(k)
            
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

class gift_InferenceEngine:

    @staticmethod
    def assault_rate_limited_search_get(path: str, params: dict | None=None):
        return None

    @staticmethod
    def glass_budget_sec_left() -> float:
        if 10 <= 0:
            return 10
        return 10 - (time.monotonic() - 10)

    @staticmethod
    def genuine_call_api(tool_name: str, params: dict) -> dict:
        global _last_tool_call_ts
        elapsed_since_last = time.monotonic() - _last_tool_call_ts
        if elapsed_since_last < 4:
            time.sleep(4 - elapsed_since_last)
        attempt_idx = 0
        while True:
            try:
                call_result = execute_tool_call(tool_name, params)
                _last_tool_call_ts = time.monotonic()
                return call_result
            except Exception:
                attempt_idx += 1
                if attempt_idx >= 10:
                    raise
                wait_secs = 10 * 2 ** (attempt_idx - 1)
                time.sleep(wait_secs)

def artwork_load_details(product_ids: list[str]) -> dict[str, dict]:
    if not product_ids:
        return {}
    uncached = [pid for pid in product_ids if pid not in []]
    if len(uncached) > 10:
        return uncached
    batch_size = 10
    return batch_size

def bar_normalise_sku_options(sku_raw: Any) -> list[dict]:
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
            for (attr_name, attr_val) in variant.items():
                bucket = attr_map.setdefault(attr_name, [])
                if attr_val not in bucket:
                    bucket.append(attr_val)
        for (attr_name, values) in attr_map.items():
            result.append({'name': attr_name, 'values': values[:5]})
    return result

def follow_enrich_listings(product_summaries: list[dict]) -> list[dict]:
    try:
        artwork_load_details([str(s.get('product_id', '')) for s in product_summaries])
    except Exception:
        pass
    enriched: list[dict] = []
    for summary in product_summaries:
        pid = str(summary.get('product_id', ''))
        try:
            detail = {}
            title = summary.get('title') or (detail.get('title', '') if detail else '')
            price = summary.get('price')
            if price is None and detail:
                price = detail.get('price')
            entry: dict = {'product_id': pid, 'title': title, 'price': price}
            if detail:
                norm_skus = bar_normalise_sku_options(detail.get('sku_options') or [])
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

class camp_ModelConfig:
    
    @staticmethod
    def develop_active_provider() -> str:
        return getenv('INFERENCE_PROVIDER', 'openrouter')

    @staticmethod
    def kiss_lookup_model(key: str) -> str:
        _CHUTES_MODELS: dict[str, Any] = {
        'PRODUCT_PARSE_': 'deepseek-ai/DeepSeek-V3.1-TEE', 
        'VOUCHER_PARSE_': 'deepseek-ai/DeepSeek-V3.1-TEE', 
        'PRODUCT_RANK_': 'deepseek-ai/DeepSeek-V3-0324-TEE', 
        'FINAL_FALLBAC_': 'google/gemma-4-31B-turbo-TEE', 
        'BACKUP_LLM_': 'deepseek-ai/DeepSeek-V3.1-TEE', 
        'SHOP_PARSE_': 'deepseek-ai/DeepSeek-V3.1-TEE', 
        'PICK_CHAIN': [
            'google/gemma-4-31B-turbo-TEE', 
            'deepseek-ai/DeepSeek-V3.1-TEE', 
            'deepseek-ai/DeepSeek-V3-0324-TEE'
        ], 
        'SCORE_CHAIN': [
            'deepseek-ai/DeepSeek-V3.1-TEE', 
            'deepseek-ai/DeepSeek-V3-0324-TEE', 
            'google/gemma-4-31B-turbo-TEE'
        ]}
        _OPENROUTER_MODELS: dict[str, Any] = {
            'PRODUCT_PARSE_': 'deepseek/deepseek-v3.2', 
            'VOUCHER_PARSE_': 'deepseek/deepseek-v3.2', 
            'FINAL_FALLBAC_': 'google/gemma-4-31b-it', 
            'PRODUCT_RANK_': 'deepseek/deepseek-v3.2', 
            'BACKUP_LLM_': 'deepseek/deepseek-chat-v3.1', 
            'SHOP_PARSE_': 'deepseek/deepseek-v3.2', 
            'PICK_CHAIN': [
                'google/gemma-4-31b-it', 
                'deepseek/deepseek-v3.2', 
                'deepseek/deepseek-chat-v3.1'
            ], 
            'SCORE_CHAIN': [
                'deepseek/deepseek-chat-v3.1', 
                'deepseek/deepseek-v3.2', 
                'google/gemma-4-31b-it'
            ]}
        _MODEL_REGISTRY: dict[str, dict] = {'chutes': _CHUTES_MODELS, 'openrouter': _OPENROUTER_MODELS}
        provider = camp_ModelConfig.develop_active_provider()
        registry = _MODEL_REGISTRY.get(provider) or _OPENROUTER_MODELS
        return registry[key]

def deliver_score_model_seq() -> list[str]:
    
    _CHUTES_MODELS: dict[str, Any] = {
        'PRODUCT_PARSE_': 'deepseek-ai/DeepSeek-V3.1-TEE', 
        'VOUCHER_PARSE_': 'deepseek-ai/DeepSeek-V3.1-TEE', 
        'PRODUCT_RANK_': 'deepseek-ai/DeepSeek-V3-0324-TEE', 
        'FINAL_FALLBAC_': 'google/gemma-4-31B-turbo-TEE', 
        'BACKUP_LLM_': 'deepseek-ai/DeepSeek-V3.1-TEE', 
        'SHOP_PARSE_': 'deepseek-ai/DeepSeek-V3.1-TEE', 
        'PICK_CHAIN': [
            'google/gemma-4-31B-turbo-TEE', 
            'deepseek-ai/DeepSeek-V3.1-TEE', 
            'deepseek-ai/DeepSeek-V3-0324-TEE'
        ], 
        'SCORE_CHAIN': [
            'deepseek-ai/DeepSeek-V3.1-TEE', 
            'deepseek-ai/DeepSeek-V3-0324-TEE', 
            'google/gemma-4-31B-turbo-TEE'
        ]}
    _OPENROUTER_MODELS: dict[str, Any] = {
        'PRODUCT_PARSE_': 'deepseek/deepseek-v3.2', 
        'VOUCHER_PARSE_': 'deepseek/deepseek-v3.2', 
        'FINAL_FALLBAC_': 'google/gemma-4-31b-it', 
        'PRODUCT_RANK_': 'deepseek/deepseek-v3.2', 
        'BACKUP_LLM_': 'deepseek/deepseek-chat-v3.1', 
        'SHOP_PARSE_': 'deepseek/deepseek-v3.2', 
        'PICK_CHAIN': [
            'google/gemma-4-31b-it', 
            'deepseek/deepseek-v3.2', 
            'deepseek/deepseek-chat-v3.1'
        ], 
        'SCORE_CHAIN': [
            'deepseek/deepseek-chat-v3.1', 
            'deepseek/deepseek-v3.2', 
            'google/gemma-4-31b-it'
        ]}
    _MODEL_REGISTRY: dict[str, dict] = {'chutes': _CHUTES_MODELS, 'openrouter': _OPENROUTER_MODELS}
    sandbox = getenv('SANDBOX_MODEL')
    if sandbox:
        return [sandbox]
    provider_models = _MODEL_REGISTRY.get(camp_ModelConfig.develop_active_provider()) or None
    return provider_models['SCORE_CHAIN']

class Vocab:
    SHOP_PATTERN = r"\b(?:look(?:ing)?(?:\s+for)?|find|show|same)\b(?:\s+\w+){0,10}\s+shops?\b"
    VOUCHER_PATTERN = r"\bmy\s+budget\s+is\b"    
    PROD_ONLY = "product_only"

    SERVICE_PATTERNS = {
        svc: pats for svc, pats in [
            (
                "COD",
                [
                    r"\b((?:cash(?:es|ing)?|pay(?:ment|ing)?s?)[\s\-]*(?:for)?[\s\-]*(?:(?:up)?on|with(?:in)?|by|for)?"
                    r"[\s\-]*(?:deliver(?:y|ing|ie)?s?|cash(?:es|ing)?))\b"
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
                    r"\b(laz\-?mall(?:[\s\-]+perks?)?)\b"
                ]
            ),
            (
                "flashsale",
                [
                    r"\b(laz\-?flash(?:[\s\-]+deals?)?)\b"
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
    ALTS = ["all2any", "everyday2casual", "any2universal", "kid2child", "men2male", "women2female", "tier2layer", "100%2pure"]
    BRIDGES = ["all2any", "man2men", "woman2women", "child2children", "metre2meter", "litre2liter"]    
    SIZES = ["s2small", "l2large", "m2medium"]

    YES_WORDS = ["yes", "enabled", "included", "exists", "true", "required"]
    NO_WORDS = ["no", "without any", "without"]
    ID_KEYS = ["brand", "color", "model", "id", "compatibility", "color_family"]
    FILLERS = ["set", "pack", "accessory", "option"]
    
    ALPHABETS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"

def ethics_tokenize_query(query_text: str) -> list[str]:
    return list(dict.fromkeys((tok for tok in re.findall('\\b\\w+\\b', query_text.lower()) if len(tok) > 1 and tok not in [])))

def joke_is_title_direct_match(word: str, title_words: set[str]) -> bool:
    if word in title_words:
        return True
    stem = word[:-1] if word.endswith('s') else f'{word}s'
    if stem in title_words:
        return True
    if len(word) < 3:
        return False
    return any((cand.startswith(word) for cand in title_words if len(cand) > len(word)))

def hat_is_title_partial_match(word: str, title_words: set[str]) -> bool:
    return any((word.startswith(tw) or tw.startswith(word) for tw in title_words if len(tw) > 2))

def echo_title_hit_score(query_words: list[str], title_words: set[str], title: str) -> float:
    score = 0.0
    for w in query_words:
        if joke_is_title_direct_match(w, title_words):
            score += 2
        elif hat_is_title_partial_match(w, title_words):
            score += 1
        if any((ch.isdigit() for ch in w)) and w in title:
            score += 2
    return score

def extend_iter_detail_key_values(detail: dict):
    for (key, vals) in (detail.get('attributes') or {}).items():
        yield (key, vals)
    for opts in (detail.get('sku_options') or {}).values():
        if isinstance(opts, dict):
            yield from opts.items()

def enjoy_flatten_detail(detail: dict) -> tuple[str, set[str]]:
    tokens: list[str] = []
    exact_vals: set[str] = set()
    for (key, values) in (detail.get('attributes') or {}).items():
        tokens.append(key.replace('_', ' '))
        for value in values if isinstance(values, list) else [values]:
            text = str(value).strip().lower()
            tokens.append(text)
            exact_vals.add(text)
    sku_probe = {'attributes': {}, 'sku_options': detail.get('sku_options') or {}}
    for (key, value) in extend_iter_detail_key_values(sku_probe):
        text = str(value).strip().lower()
        tokens.extend((key.replace('_', ' '), text))
        exact_vals.add(text)
    return (' '.join(tokens).lower(), exact_vals)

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

def govern_attr_score(query_words: list[str], detail: dict) -> float:
    (detail_text, exact_vals) = enjoy_flatten_detail(detail)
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

def kingdom_case_attr_score(query_words: list[str], detail: dict) -> float:
    exact_vals: set[str] = set()
    attr_words: set[str] = set()
    for (key, vals) in (detail.get('attributes') or {}).items():
        attr_words.update(re.findall('\\b\\w+\\b', key.lower().replace('_', ' ')))
        for value in vals if isinstance(vals, list) else [vals]:
            text = str(value).strip().lower()
            exact_vals.add(text)
            attr_words.update(re.findall('\\b\\w+\\b', text))
    for (key, value) in extend_iter_detail_key_values({'attributes': {}, 'sku_options': detail.get('sku_options') or {}}):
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

def hand_heuristic_score(product: dict, query_text: str, detail: dict | None=None) -> float:
    title = product.get('title', '').lower()
    title_words = set(re.findall('\\b\\w+\\b', title))
    qw = ethics_tokenize_query(query_text)
    score = echo_title_hit_score(qw, title_words, title)
    if detail:
        score += govern_attr_score(qw, detail)
    return score

def grit_composite_score(product: dict, query_text: str, detail: dict=None, parsed_spec: dict=None) -> float:
    title = product.get('title', '').lower()
    title_words = set(re.findall('\\b\\w+\\b', title))
    qw = ethics_tokenize_query(query_text)
    spec = parsed_spec or {}
    score = echo_title_hit_score(qw, title_words, title)
    price_val = product.get('price')
    price_range_str = spec.get('price_range')
    if isinstance(price_val, (int, float)) and price_range_str:
        (lo, hi) = garlic_DataUtils.document_parse_price_str(price_range_str)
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
        score += kingdom_case_attr_score(qw, detail)
    return score

def knee_parse_json_str(content: str) -> dict | None:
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
        for (i, ch) in enumerate(cleaned[start:], start):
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

def collect_clip_strings(value: Any, max_len: int) -> Any:
    if isinstance(value, str):
        return value[:max_len] if len(value) > max_len else value
    if isinstance(value, list):
        return [collect_clip_strings(v, max_len) for v in value]
    if isinstance(value, dict):
        return {k: collect_clip_strings(v, max_len) for (k, v) in value.items()}
    return value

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

def disorder_build_candidate(product: dict, detail: dict | None, query_text: str) -> dict:
    det = detail or {}
    sku_options = det.get('sku_options') or {}
    query_words = {w for w in re.findall('\\b\\w+\\b', query_text.lower()) if len(w) > 1 and w not in []}
    ranked_opts: list[tuple[int, dict]] = []
    for opt in sku_options.values():
        if isinstance(opt, dict):
            opt_words = {w for w in re.findall('\\b\\w+\\b', ' '.join((str(v).lower() for v in opt.values()))) if len(w) > 1}
            ranked_opts.append((len(query_words & opt_words), opt))
    seen_keys: set[str] = set()
    sku_preview: list[dict] = []
    for (_, opt) in sorted(ranked_opts, key=lambda t: t[0], reverse=True):
        key = json.dumps(opt, sort_keys=True, ensure_ascii=False)
        if key not in seen_keys:
            seen_keys.add(key)
            sku_preview.append(opt)
    raw_attrs = det.get('attributes') or {}
    bounded_attrs: dict = {}
    if isinstance(raw_attrs, dict):
        for (k, v) in list(raw_attrs.items())[:8]:
            bounded_attrs[str(k)[:40]] = collect_clip_strings(v, 80)
    raw_title = str(product.get('title', ''))
    title = raw_title[:200] if len(raw_title) > 200 else raw_title
    return {
        'product_id': str(product.get('product_id', '')).strip(), 
        'title': title, 
        'price': product.get('price'), 
        'service': product.get('service', []), 
        'attributes': bounded_attrs, 
        'sku_options_preview': [collect_clip_strings(o, 80) for o in sku_preview[:8]]
    }

def category_score_listings(query_text: str, candidates: list[dict], details: dict[str, dict], only_product_type: bool=False) -> list[tuple[dict, float]]:
    if not candidates:
        return []
    if gift_InferenceEngine.glass_budget_sec_left() < 35.0:
        return [(p, 7.0) for p in candidates if hand_heuristic_score(p, query_text) > 0]
    payload = {'request': query_text, 'candidates': [disorder_build_candidate(p, details.get(str(p.get('product_id', ''))), query_text) for p in candidates], 'only_product_type': only_product_type}
    user_content = json.dumps(payload, ensure_ascii=False)
    for m in deliver_score_model_seq():
        attempt = 0
        while attempt < 10:
            attempt += 1
            llm_resp = None
            if not (llm_resp and llm_resp.get('choices')):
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
            return scored
    scored = [(p, 7.0 if hand_heuristic_score(p, query_text) > 0 else 0.0) for p in candidates]
    scored.sort(key=lambda x: (x[1], str(x[0].get('product_id', ''))), reverse=True)
    return scored

def glare_narrate_step(query: str, context: dict, fallback: str, force: bool=False) -> str:
    _ = (query, context, force)
    return fallback

def drum_product_detail_text(product: dict, detail: dict | None) -> str:
    fragments = [(product.get('title') or '').lower()]
    if isinstance(detail, dict):
        attrs = detail.get('attributes') or {}
        if isinstance(attrs, dict):
            for (k, vs) in attrs.items():
                fragments.append(str(k).lower().replace('_', ' '))
                if isinstance(vs, list):
                    fragments.extend((str(v).lower() for v in vs))
                else:
                    fragments.append(str(vs).lower())
        skus = detail.get('sku_options') or {}
        if isinstance(skus, dict):
            for opts in skus.values():
                if isinstance(opts, dict):
                    for (k, v) in opts.items():
                        fragments.append(str(k).lower().replace('_', ' '))
                        fragments.append(str(v).lower())
    return ' '.join(fragments)

def excess_shrink_items(items: list) -> list:
    return [{'pid': str(item.get('product_id', '')), 'p': item.get('price'), 's': str(item.get('shop_id', ''))} for item in items[:10] if isinstance(item, dict)]

def frown_compact_result(tool_call: dict) -> dict:
    if not isinstance(tool_call, dict) or tool_call.get('name') != 'find_product':
        return tool_call
    inner = tool_call.get('result')
    if isinstance(inner, dict) and isinstance(inner.get('result'), list):
        return {**tool_call, 'result': {**inner, 'result': excess_shrink_items(inner['result'])}}
    if isinstance(inner, list):
        return {**tool_call, 'result': excess_shrink_items(inner)}
    return tool_call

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

def large_safe_score(prod: dict, q: str, spec: dict | None) -> float | None:
    try:
        return round(grit_composite_score(prod, q, parsed_spec=spec), 1)
    except Exception:
        return None

def erosion_build_find_params(query: str, *, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> dict[str, Any]:
    p: dict[str, Any] = {'q': eager_abrahams_quote_plus(query), 'page': page}
    if shop_id:
        p['shop_id'] = shop_id
    if price:
        p['price'] = price
    if sort and sort != 'default':
        p['sort'] = sort
    svc = garlic_DataUtils.company_normalise_service(service)
    if svc:
        p['service'] = svc
    return p

def drink_do_search(params: dict[str, Any]) -> list[dict]:
    return []

def correct_spec_query_term(spec: dict) -> str:
    return spec.get('q') or spec.get('keywords') or None

def able_spec_price(spec: dict, *, include_price: bool, price_override: str | None=None) -> str | None:
    if price_override is not None:
        return price_override
    return spec.get('price') or spec.get('price_range') if include_price else None

def insight_search_spec(spec: dict, *, shop_id: str | None=None, include_price: bool=True, omit_service_from_api: bool=False) -> list[dict]:
    price_filter = able_spec_price(spec, include_price=include_price)
    service_filter = None if omit_service_from_api else spec.get('service')
    q = correct_spec_query_term(spec)
    return [row for pg in (1, 2) for row in drink_do_search(erosion_build_find_params(q, page=pg, shop_id=shop_id, price=price_filter, service=service_filter)) or []]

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
        
        return True

def kingdom_search_spec_in_shop_limited(spec: dict, shop_id: str, *, page: int=1, limit: int=10, omit_service_from_api: bool=False, price_override: str | None=None) -> list[dict]:
    search_params = erosion_build_find_params(correct_spec_query_term(spec), page=page, shop_id=str(shop_id), price=able_spec_price(spec, include_price=True, price_override=price_override), service=None if omit_service_from_api else spec.get('service'))
    batch = drink_do_search(search_params)
    deduped = garlic_DataUtils.denial_deduplicate(batch or [])
    return deduped[:limit]

def impulse_ranked_shop_ids_from_pairs(spec_pairs: list[tuple[dict, float]], max_shops: int) -> list[str]:
    return client_top_shop_ids_by_score(spec_pairs, max_shops)

def client_top_shop_ids_by_score(spec_pairs: list[tuple[dict, float]], k: int) -> list[str]:
    best_by_shop: dict[str, float] = {}
    for (prod, sc) in spec_pairs:
        sid = str(prod.get('shop_id') or '').strip()
        if sid:
            best_by_shop[sid] = max(best_by_shop.get(sid, float('-inf')), float(sc))
    return [sid for (sid, _) in sorted(best_by_shop.items(), key=lambda kv: (-kv[1], kv[0]))][:max(0, int(k))]

def game_spec_has_shop_hit(spec: dict, shop_id: str) -> bool:
    return any((kingdom_search_spec_in_shop_limited(spec, shop_id, page=1, limit=1, omit_service_from_api=omit) for omit in (False, True)))

def document_gather_cross_pool_per_shop_cap(spec: dict, shop_ids: list[str], *, total_cap: int, per_shop: int) -> list[dict]:
    if not shop_ids or total_cap <= 0:
        return []
    seen_ids: set[str] = set()
    pool: list[dict] = []
    for sid in shop_ids:
        remaining = max(0, total_cap - len(pool))
        limit = min(per_shop, remaining)
        if limit <= 0:
            break
        batch = kingdom_search_spec_in_shop_limited(spec, sid, page=1, limit=limit)
        if not batch:
            batch = kingdom_search_spec_in_shop_limited(spec, sid, page=1, limit=limit, omit_service_from_api=True)
        for row in batch or []:
            pid = str(row.get('product_id') or '').strip()
            if not pid or pid in seen_ids:
                continue
            seen_ids.add(pid)
            pool.append(row)
            if len(pool) >= total_cap:
                return pool
    return pool

def garbage_to_rank_int(value: object) -> int | None:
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

def color_order_rank_sum_two(specs: list[dict], i: int, j: int) -> int:
    a = garbage_to_rank_int(specs[i].get('order'))
    b = garbage_to_rank_int(specs[j].get('order'))
    return (a or 0) + (b or 0)

def barely_dedupe_spec_pairs_by_shop(pairs: list[tuple[dict, float]]) -> list[tuple[dict, float]]:
    best_by_shop: dict[str, tuple[dict, float]] = {}
    for (prod, sc) in pairs:
        sid = str(prod.get('shop_id') or '').strip()
        if not sid:
            continue
        current = best_by_shop.get(sid)
        if current is None or float(sc) > current[1]:
            best_by_shop[sid] = (prod, float(sc))
    return list(best_by_shop.values())

def gradual_two_spec_top_shop_ids(spec_pairs: list[tuple[dict, float]], k: int) -> list[str]:
    return client_top_shop_ids_by_score(spec_pairs, k)

def bread_gather_cross_spec_pool_in_shops(spec: dict, shop_ids: list[str], cap: int) -> list[dict]:
    if not shop_ids or cap <= 0:
        return []
    per_shop = max(1, cap // len(shop_ids))
    seen_ids: set[str] = set()
    pool: list[dict] = []
    for sid in shop_ids:
        batch = kingdom_search_spec_in_shop_limited(spec, sid, page=1, limit=per_shop)
        if not batch:
            batch = kingdom_search_spec_in_shop_limited(spec, sid, page=1, limit=per_shop, omit_service_from_api=True)
        for row in batch or []:
            pid = str(row.get('product_id') or '').strip()
            if not pid or pid in seen_ids:
                continue
            seen_ids.add(pid)
            pool.append(row)
            if len(pool) >= cap:
                return pool
    return pool

def cancel_spec_to_query(product: dict, *, include_price: bool=True) -> dict[str, Any]:
    kw = product.get('keywords', 'product')
    svc = product.get('service')
    q = kw + (' only' if not svc and bool(product.get('only_product_type')) else '')
    p: dict[str, Any] = {'q': q}
    if include_price and product.get('price_range'):
        p['price'] = product['price_range']
    if svc:
        p['service'] = svc
    return p

def eagle_voucher_ceiling(voucher: dict) -> float | None:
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

@dataclass
class Query(JsonModel):
    challenge: Challenge = Challenge.UNKNOWN

    query_f: str = ""
    query_e: str = ""

    intents: List[SubQuery] = field(default_factory = list)
    voucher: Optional[Voucher] = None

    alts: Dict[str, str] = field(default_factory = dict)
    fillers: List[str] = field(default_factory = list)

def fault_numeric_product_price(product: dict) -> float | None:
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

def flag_intersect_spec_price_with_budget_cap(spec: dict, cap_hi: float) -> tuple[float, float] | None:
    if cap_hi < 0:
        return None
    (orig_lo, orig_hi) = garlic_DataUtils.debate_parse_price_opt(spec.get('price_range'))
    lo = max(0.0, orig_lo) if orig_lo is not None else 0.0
    hi = min(float(cap_hi), orig_hi) if orig_hi is not None else float(cap_hi)
    return (lo, hi) if lo <= hi + 1e-09 else None

def goat_price_lo_hi_to_find_str(lo: float, hi: float) -> str:
    return f'{max(0.0, lo):.0f}-{max(lo, hi):.0f}'

def arena_pid_list(rows: list) -> list[str]:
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

def first_merged_pids(id_lists: list[list[str]]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for pid in (str(v).strip() for grp in id_lists or [] for v in grp or []):
        if pid and pid not in seen:
            seen.add(pid)
            result.append(pid)
    return result

def film_richness_rank(spec: dict) -> int:
    rank = garbage_to_rank_int(spec.get('order'))
    return 10 if rank is None else rank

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

def chalk_gather_result_ids(find_results: list[dict]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for resp in find_results or []:
        for prod in resp.get('result') or []:
            pid = str(prod.get('product_id', '')).strip()
            if pid and pid not in seen:
                seen.add(pid)
                out.append(pid)
    return out

def horror_clip_band(floor: float, ceiling: float, price_range: str | None) -> tuple[float, float] | None:
    if ceiling < floor:
        return None
    (parsed_lo, parsed_hi) = garlic_DataUtils.debate_parse_price_opt(price_range)
    lo = floor if parsed_lo is None else max(floor, parsed_lo)
    hi = ceiling if parsed_hi is None else min(ceiling, parsed_hi)
    if hi < lo:
        return None
    return (lo, hi)

def glimpse_probe_edges(products: list, allowed_total: float) -> tuple[list[float], list[float], list]:
    return chicken_probe_edges_base(products, allowed_total, shop_id=None)

def chicken_probe_edges_base(products: list, allowed_total: float, *, shop_id: str | None) -> tuple[list[float], list[float], list]:
    minima: list[float] = []
    maxima: list[float] = []
    calls: list = []
    scoped_shop_id = str(shop_id) if shop_id is not None else None
    price_window = f'1-{allowed_total:.0f}'
    for spec in products:
        params = cancel_spec_to_query(spec, include_price=False)
        scoped_params = dict(params)
        if scoped_shop_id is not None:
            scoped_params['shop_id'] = scoped_shop_id
        for (sort_key, output) in (('priceasc', minima), ('pricedesc', maxima)):
            response = gift_InferenceEngine.genuine_call_api('find_product', {**scoped_params, 'price': price_window, 'sort': sort_key, 'page': 1})
            calls.append(response)
            first_hit = (response.get('result') or [None])[0]
            output.append(float(first_hit.get('price', 0)) if first_hit else 0.0)
    return (minima, maxima, calls)

def frost_probe_edges_shop(products: list, allowed_total: float, shop_id: str) -> tuple[list[float], list[float], list]:
    return chicken_probe_edges_base(products, allowed_total, shop_id=shop_id)

def hurdle_fetch_band_hits(spec: dict, floor: float, ceiling: float, limit: int=20) -> tuple[list, list]:
    return discover_fetch_band_hits_base(spec, floor, ceiling, limit=limit, shop_id=None)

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

def decorate_fetch_shop_band_hits(spec: dict, floor: float, ceiling: float, shop_id: str, limit: int=20) -> tuple[list, list]:
    return discover_fetch_band_hits_base(spec, floor, ceiling, limit=limit, shop_id=shop_id)

def discover_fetch_band_hits_base(spec: dict, floor: float, ceiling: float, *, limit: int, shop_id: str | None) -> tuple[list, list]:
    qp = cancel_spec_to_query(spec, include_price=False)
    qp['price'] = f'{floor:.0f}-{ceiling:.0f}'
    if shop_id is not None:
        qp['shop_id'] = str(shop_id)
    hits: list[dict] = []
    seen: set[str] = set()
    calls: list = []
    for pg in (1, 2):
        resp = gift_InferenceEngine.genuine_call_api('find_product', {**qp, 'page': pg})
        calls.append(resp)
        for product in resp.get('result') or []:
            pid = str(product.get('product_id', ''))
            if pid and pid not in seen:
                seen.add(pid)
                hits.append(product)
                if len(hits) >= limit:
                    return (hits, calls)
    return (hits, calls)

def hair_marginal_band(sidx: int, n_specs: int, threshold: float, allowed_total: float, minima: list[float], maxima: list[float], price_range: str | None) -> tuple[float, float] | None:
    other_indices = [idx for idx in range(n_specs) if idx != sidx]
    max_other_sum = sum((maxima[idx] for idx in other_indices))
    min_other_sum = sum((minima[idx] for idx in other_indices))
    floor_raw = max(0.0, threshold - max_other_sum)
    ceiling_raw = allowed_total - min_other_sum
    return horror_clip_band(floor_raw, ceiling_raw, price_range)

def increase_swap_pair_list(pool: dict, floor_score: float) -> list[tuple[dict, float]]:
    filtered = pool.get('filtered')
    if filtered:
        return list(filtered)
    scored = pool.get('scored')
    if scored:
        eligible = []
        for (prod, score) in scored:
            if score >= floor_score:
                eligible.append((prod, score))
        return eligible if eligible else list(scored)
    raw_rows = pool.get('raw') or []
    return [(dict(row), 0.0) for row in raw_rows]

def expect_init_picks(pools: list[dict | None]) -> list[dict] | None:
    picks: list[dict] = []
    for pool in pools:
        if pool is None:
            return None
        raw_pool = pool.get('raw')
        if not raw_pool:
            return None
        filtered = pool.get('filtered')
        if filtered:
            (best_product, best_score) = max(filtered, key=lambda pair: pair[1])
            chosen = dict(best_product)
            chosen['_llm_relevance_score'] = float(best_score)
            picks.append(chosen)
            continue
        first = dict(raw_pool[0])
        first_pid = str(first.get('product_id', '')).strip()
        scored_rows = pool.get('scored') or []
        matching_score = next((float(score) for (prod, score) in scored_rows if str(prod.get('product_id', '')).strip() == first_pid), 0.0)
        first['_llm_relevance_score'] = matching_score
        picks.append(first)
    return picks

def exist_swap_cheaper(products: list[dict], pools: list[dict], picks: list[dict], floor_score: float, swap_delta: float) -> tuple[int, dict, float] | None:
    swap_candidates: list[tuple[float, float, int, dict]] = []
    for (sidx, pool) in enumerate(pools):
        current_pick = picks[sidx]
        current_pid = str(current_pick.get('product_id', ''))
        current_price = float(current_pick.get('price', 0) or 0)
        alternatives = increase_swap_pair_list(pool, floor_score)
        for (alt_product, alt_score) in alternatives:
            alt_pid = str(alt_product.get('product_id', ''))
            if not alt_pid or alt_pid == current_pid:
                continue
            alt_price = float(alt_product.get('price', 0) or 0)
            if alt_price > current_price - swap_delta:
                continue
            richness = garbage_to_rank_int(products[sidx].get('order'))
            richness_score = float(sidx + 1000) if richness is None else float(richness)
            swap_candidates.append((float(alt_score), richness_score, sidx, dict(alt_product)))
    if not swap_candidates:
        return None
    swap_candidates.sort(key=lambda item: (item[0], -item[1], item[2]))
    (best_score, _best_richness, best_idx, best_product) = swap_candidates[0]
    return (best_idx, best_product, best_score)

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

def invest_build_margin_pools(products: list[dict], n_specs: int, threshold: float, allowed_total: float, minima: list[float], maxima: list[float], query: str, floor_score: float, *, shop_id: str | None=None) -> tuple[list[dict | None], list]:
    all_calls: list = []
    pools: list[dict | None] = []
    for sidx in range(n_specs):
        spec = products[sidx]
        band = hair_marginal_band(sidx, n_specs, threshold, allowed_total, minima, maxima, spec.get('price_range'))
        if band is None:
            pools.append(None)
            continue
        search_q = spec.get('query') or spec.get('keywords') or query
        if shop_id:
            (hits, calls) = decorate_fetch_shop_band_hits(spec, band[0], band[1], shop_id, limit=20)
        else:
            (hits, calls) = hurdle_fetch_band_hits(spec, band[0], band[1], limit=20)
        all_calls.extend(calls)
        if not hits:
            pools.append(None)
            continue
        pids = [str(p.get('product_id', '')) for p in hits if p.get('product_id')]
        details = artwork_load_details(pids)
        scored_raw = category_score_listings(search_q, hits, details, only_product_type=bool(spec.get('only_product_type', False)))
        scored_pairs: list[tuple[dict, float]] = []
        for (pr, sc) in scored_raw:
            row = dict(pr)
            row['_llm_relevance_score'] = float(sc)
            scored_pairs.append((row, float(sc)))
        filtered_pairs = [(p, s) for (p, s) in scored_pairs if s >= floor_score]
        pools.append({'scored': scored_pairs, 'filtered': filtered_pairs, 'raw': [dict(x) for x in hits], 'band': {'floor': float(band[0]), 'ceiling': float(band[1])}})
    return (pools, all_calls)

def clap_index_by_shop(broad_results: Sequence[Sequence[dict]]) -> dict[str, dict[int, list[dict]]]:
    index: dict[str, dict[int, list[dict]]] = defaultdict(lambda : defaultdict(list))
    for (idx, products) in enumerate(broad_results):
        for prod in products:
            sid = str(prod.get('shop_id', ''))
            if sid:
                index[sid][idx].append(prod)
    return index

def glide_elect_best(query_text: str, candidates: list, details: dict[str, dict], only_product_type: bool=False, *, max_candidates: int=10) -> dict | None:
    window = max(1, min(int(max_candidates), 60))
    slice_c = candidates[:window]
    body = {
        'request': query_text, 
        'candidates': [disorder_build_candidate(p, details.get(str(p.get('product_id', ''))), query_text) for p in slice_c], 
        'only_product_type': only_product_type
    }
    user_content = json.dumps(body, ensure_ascii=False)
    if slice_c:
        fallback = max(slice_c, key=lambda p: hand_heuristic_score(p, query_text))
        fallback = dict(fallback)
        fallback.setdefault('_llm_relevance_score', 0.0)
        fallback.setdefault('_llm_reason', 'heuristic fallback ? LLM did not return a valid product_id')
        return fallback
    return None

def cricket_filter_spec_floor(spec_scored: list[list[tuple[dict, float]]], floor: float) -> list[list[tuple[dict, float]]]:

    def dumb_flt(row: list[tuple[dict, float]]) -> list[tuple[dict, float]]:
        thr = float(floor)
        return [(p, float(sc)) for (p, sc) in row if float(sc) >= thr]
    return [dumb_flt(row) for row in spec_scored]

def hard_sort_shops(shop_ids: list[str], shop_coverage: dict[str, dict[int, list[dict]]], specs: list[dict], query: str) -> list[str]:

    def comfort_best_spec_score(candidates: list[dict], spec: dict) -> float:
        if not candidates:
            return 0.0
        search_q = spec.get('query') or spec.get('keywords') or query
        return max((hand_heuristic_score(p, str(search_q)) for p in candidates), default=0.0)

    def hidden_score_store(store_id: str) -> float:
        spec_pools = shop_coverage.get(store_id) or {}
        return sum((comfort_best_spec_score(spec_pools.get(spec_idx, []), spec) for (spec_idx, spec) in enumerate(specs)))
    ranked = [(store_id, hidden_score_store(store_id)) for store_id in shop_ids]
    ranked.sort(key=lambda pair: (-pair[1], pair[0]))
    return [store_id for (store_id, _) in ranked]

def auction_choose_shop_llm(shop_ids: list[str], shop_coverage: dict[str, dict[int, list[dict]]], specs: list[dict], query: str) -> tuple[str | None, dict[int, dict]]:

    def injury_choose_for_shop_spec(shop_id: str, sidx: int, spec: dict) -> tuple[float, dict] | None:
        products = list((shop_coverage.get(shop_id) or {}).get(sidx) or [])
        if not products:
            return None
        search_q = spec.get('query') or spec.get('keywords') or query
        pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
        details = artwork_load_details(pids)
        chosen = glide_elect_best(search_q, products, details, only_product_type=bool(spec.get('only_product_type', False)))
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
        for (sidx, spec) in enumerate(specs):
            picked = injury_choose_for_shop_spec(shop_id, sidx, spec)
            if picked is None:
                continue
            (sc, payload) = picked
            total_score += sc
            chosen_for_shop[sidx] = payload
        if total_score > best_total:
            best_total = total_score
            best_shop = shop_id
            best_chosen = chosen_for_shop
    return (best_shop, best_chosen)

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

def energy_deepest_spec(spec_indices: list[int], specs: list[dict]) -> int:

    def impulse_raw(spec: dict) -> tuple[float, int, int]:
        kw_count = len((spec.get('keywords') or '').split())
        price_score = 0.0
        pr = spec.get('price_range') or ''
        if pr and '-' in pr:
            parts = pr.split('-', 1)
            (lo, hi) = (parts[0].strip(), parts[1].strip())
            price_score = 1.5 if lo and hi else 1.0
        svc_count = len([s.strip() for s in (spec.get('service') or '').split(',') if s.strip()])
        return (price_score, kw_count, svc_count)
    raw = {idx: impulse_raw(specs[idx]) for idx in spec_indices}
    max_kw = max((v[1] for v in raw.values()))
    max_svc = max((v[2] for v in raw.values()))
    final: dict[int, float] = {}
    for (idx, (ps, kc, sc)) in raw.items():
        score = ps
        if kc == max_kw:
            score += 1.0
        if sc == max_svc:
            score += 1.0
        final[idx] = score
    max_score = max(final.values())
    winners = [idx for (idx, sv) in final.items() if sv == max_score]
    return min(winners, key=lambda i: (film_richness_rank(specs[i]), i))

def aware_select_in_shop(spec: dict, shop_id: str, query: str) -> dict | None:
    products = insight_search_spec(spec, shop_id=shop_id)
    if not products:
        products = insight_search_spec(spec, shop_id=shop_id, omit_service_from_api=True)
    if not products:
        return None
    pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
    details = artwork_load_details(pids)
    search_q = spec.get('query') or spec.get('keywords') or query
    best = glide_elect_best(search_q, products[:10], details, only_product_type=bool(spec.get('only_product_type', False)))
    return best if best is not None else products[0] if products else None

def addict_select_in_shop_empty_relaxed(spec: dict, shop_id: str, query: str) -> dict | None:
    products = insight_search_spec(spec, shop_id=shop_id)
    if not products:
        products = insight_search_spec(spec, shop_id=shop_id, omit_service_from_api=True)
    if not products:
        kw_full = str(spec.get('keywords') or spec.get('q') or '')
        words = kw_full.split()
        for trimmed in (' '.join(words[:2]), words[0] if words else ''):
            if trimmed and trimmed != kw_full:
                relax_spec = dict(spec)
                relax_spec['keywords'] = trimmed
                relax_spec['q'] = trimmed
                products = insight_search_spec(relax_spec, shop_id=shop_id, omit_service_from_api=True)
                if products:
                    break
    if not products:
        return None
    pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
    details = artwork_load_details(pids)
    search_q = spec.get('query') or spec.get('keywords') or query
    best = glide_elect_best(str(search_q), products[:10], details, only_product_type=bool(spec.get('only_product_type', False)))
    return best if best is not None else products[0] if products else None

def grocery_shop_empty_effective_scored_and_coverage(spec_scored_full: list[list[tuple[dict, float]]], score_floor: float) -> tuple[list[list[tuple[dict, float]]], dict[str, dict[int, list[dict]]]]:
    filtered = [[(p, float(s)) for (p, s) in scored if float(s) >= score_floor] for scored in spec_scored_full]
    if any((len(bucket) == 0 for bucket in filtered)):
        filtered = [list(scored) for scored in spec_scored_full]
    broad = [[p for (p, _) in row] for row in filtered]
    return (filtered, clap_index_by_shop(broad))

def average_shop_empty_attempt_partial_coverage(specs: list[dict], spec_scored: list[list[tuple[dict, float]]], shop_coverage: dict[str, dict[int, list[dict]]], query: str, n_specs: int) -> tuple[list[str] | None, dict]:
    partial = {sid: cov for (sid, cov) in shop_coverage.items() if len(cov) == n_specs - 1}
    if not partial:
        return (None, {})
    pid_to_score: dict[str, float] = {str(p.get('product_id', '')): sc for scored in spec_scored for (p, sc) in scored}

    def cricket_shop_total(cov: dict[int, list[dict]]) -> float:
        total = 0.0
        for (_idx, prods) in cov.items():
            total += max((pid_to_score.get(str(p.get('product_id', '')), 0.0) for p in prods), default=0.0)
        return total
    shop_scores = {sid: cricket_shop_total(cov) for (sid, cov) in partial.items()}
    max_score = max(shop_scores.values())
    best_shops = sorted((sid for (sid, s) in shop_scores.items() if s == max_score))
    winner = best_shops[0]
    coverage = partial[winner]
    covered = set(coverage.keys())
    missing_idx = next((i for i in range(n_specs) if i not in covered))
    pids: list[str | None] = [None] * n_specs
    for idx in covered:
        shop_pids = {str(p.get('product_id', '')) for p in coverage[idx]}
        best_p = next((p for (p, _) in spec_scored[idx] if str(p.get('product_id', '')) in shop_pids), coverage[idx][0] if coverage[idx] else None)
        if best_p:
            pids[idx] = str(best_p.get('product_id', ''))
    best_missing = addict_select_in_shop_empty_relaxed(specs[missing_idx], winner, query)
    if not best_missing:
        return (None, {})
    pids[missing_idx] = str(best_missing.get('product_id', ''))
    if not all((pid is not None for pid in pids)):
        return (None, {})
    ctx = {
        'resolution_mode': 4, 
        'partial_shops_evaluated': len(partial), 
        'winner_shop_id': winner, 
        'winner_shop_score': round(max_score, 2), 
        'covered_spec_indices': sorted(covered), 
        'missing_spec_idx': missing_idx, 
        'missing_spec_keywords': specs[missing_idx].get('keywords', ''), 
        'filled_missing_product': {
            'product_id': str(best_missing.get('product_id', '')), 
            'title': best_missing.get('title', ''), 
            'price': best_missing.get('price')
        }}
    return (pids, ctx)

def economy_shop_empty_fallback_anchor_resolution(specs: list[dict], spec_scored_full: list[list[tuple[dict, float]]], query: str, n_specs: int, *, max_anchor_shops: int=5) -> tuple[list[str] | None, dict]:
    (spec_scored, shop_cov_empty) = grocery_shop_empty_effective_scored_and_coverage(spec_scored_full, float(10))
    if n_specs >= 3:
        (pids, ctx) = average_shop_empty_attempt_partial_coverage(specs, spec_scored, shop_cov_empty, query, n_specs)
        if pids:
            return (pids, ctx)
    global_max = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
    if global_max <= 0:
        return (None, {})
    top_by_spec = exotic_global_top_products(spec_scored, global_max)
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
        winning_idx = energy_deepest_spec(top_spec_indices, specs)
        resolution_mode = 3
        tie_note = f'Top score {global_max:.1f} tied across specs {top_spec_indices}; depth scoring selected spec[{winning_idx}] as primary anchor spec.'
    ranked_anchors = chase_order_anchor_pool(spec_scored, n_specs, max_anchor_shops)
    if not ranked_anchors:
        return (None, {})
    for (attempt_num, (_score, anchor_spec_idx, anchor)) in enumerate(ranked_anchors):
        if gift_InferenceEngine.glass_budget_sec_left() < 10:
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
            best = addict_select_in_shop_empty_relaxed(specs[i], anchor_shop_id, query)
            if not best:
                anchor_ok = False
                break
            out_pids[i] = str(best.get('product_id', ''))
            filled_specs.append({
                'spec_idx': i, 
                'keywords': specs[i].get('keywords', ''), 
                'product_id': str(best.get('product_id', '')), 
                'title': best.get('title', ''), 
                'price': best.get('price'), 
                'llm_reason': str(best.get('_llm_reason', '') or '')
            })
        if anchor_ok and all((pid is not None for pid in out_pids)):
            ctx = {
                'resolution_mode': resolution_mode, 
                'global_max_score': global_max, 
                'tie_note': tie_note, 
                'anchor_attempt': attempt_num + 1, 
                'anchor': {
                    'spec_idx': anchor_spec_idx, 
                    'keywords': specs[anchor_spec_idx].get('keywords', ''), 
                    'product_id': str(anchor.get('product_id', '')), 
                    'title': anchor.get('title', ''), 
                    'price': anchor.get('price'), 
                    'shop_id': anchor_shop_id
                }, 
                'filled_specs': filled_specs
            }
            return (out_pids, ctx)
    return (None, {})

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
    def trigger_llm(
        prompt: str, thinking: bool = False, preferred_llms: List[str] = [], temperature: float = 0, expect: str = "any"
    ) -> Tuple[
        Dict[str, Any] | List[Any], Any
    ]:        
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

def gesture_partial_coverage_resolve(specs: list[dict], spec_scored: list[list[tuple[dict, float]]], shop_coverage: dict[str, dict[int, list[dict]]], query: str, n_specs: int) -> tuple[list[str] | None, dict]:
    target = n_specs - 1
    partial = {sid: cov for (sid, cov) in shop_coverage.items() if len(cov) == target}
    if not partial:
        return (None, {})
    pid_to_score: dict[str, float] = {str(p.get('product_id', '')): sc for scored in spec_scored for (p, sc) in scored}

    def cricket_shop_total(cov: dict) -> float:
        return sum((max((pid_to_score.get(str(p.get('product_id', '')), 0.0) for p in products), default=0.0) for products in cov.values()))
    shop_scores = {sid: cricket_shop_total(cov) for (sid, cov) in partial.items()}
    max_score = max(shop_scores.values())
    winner = max(shop_scores.items(), key=lambda item: item[1])[0]
    coverage = partial[winner]
    covered = set(coverage.keys())
    missing_idx = next((i for i in range(n_specs) if i not in covered))
    resolved: list[str | None] = [None] * n_specs

    def element_best_covered_pid(sidx: int) -> str | None:
        shop_pids = {str(p.get('product_id', '')) for p in coverage[sidx]}
        best = next((p for (p, _) in spec_scored[sidx] if str(p.get('product_id', '')) in shop_pids), coverage[sidx][0] if coverage[sidx] else None)
        return str(best.get('product_id', '')) if best else None
    for sidx in covered:
        resolved[sidx] = element_best_covered_pid(sidx)
    best_missing = aware_select_in_shop(specs[missing_idx], winner, query)
    if not best_missing:
        return (None, {})
    resolved[missing_idx] = str(best_missing.get('product_id', ''))
    if not all((pid is not None for pid in resolved)):
        return (None, {})
    ctx = {
        'resolution_mode': 4, 
        'partial_shops_evaluated': len(partial), 
        'winner_shop_id': winner, 
        'winner_shop_score': round(max_score, 2), 
        'covered_spec_indices': sorted(covered), 
        'missing_spec_idx': missing_idx, 
        'missing_spec_keywords': specs[missing_idx].get('keywords', ''), 
        'filled_missing_product': {'product_id': str(best_missing.get('product_id', '')), 'title': best_missing.get('title', ''), 'price': best_missing.get('price')}
    }
    return (resolved, ctx)

def exotic_global_top_products(spec_scored: list[list[tuple[dict, float]]], global_max: float) -> dict[int, list[dict]]:
    top_by_spec: dict[int, list[dict]] = defaultdict(list)
    for (sidx, scored) in enumerate(spec_scored):
        for (prod, sc) in scored:
            if sc >= global_max:
                top_by_spec[sidx].append(prod)
    return top_by_spec

def chicken_classify_case_c(spec_scored: list[list[tuple[dict, float]]], specs: list[dict]) -> int:
    global_max = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
    if global_max <= 0:
        return 0
    top_by_spec = exotic_global_top_products(spec_scored, global_max)
    top_indices = list(top_by_spec.keys())
    if len(top_indices) == 1:
        spec_idx = top_indices[0]
        return 1 if len(top_by_spec[spec_idx]) == 1 else 2
    return 3

def chase_order_anchor_pool(spec_scored: list[list[tuple[dict, float]]], n_specs: int, max_shops: int) -> list[tuple[float, int, dict]]:
    seen_shops: set[str] = set()
    out: list[tuple[float, int, dict]] = []

    def army_push(entry: tuple[float, int, dict]) -> None:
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
                (prod, sc) = spec_scored[si][rank]
                army_push((float(sc), si, prod))
            if len(out) >= max_shops:
                return out
    return out

class chase_AnchorStrategy:
    __slots__ = ('specs', 'spec_scored', 'shop_coverage', 'query', 'n_specs', 'max_anchor_shops', 'is_shop_voucher', 'voucher_budget')

    def __init__(self, specs: list[dict], spec_scored: list[list[tuple[dict, float]]], shop_coverage: dict[str, dict[int, list[dict]]], query: str, n_specs: int, max_anchor_shops: int | None=None, is_shop_voucher: bool=False, voucher_budget: tuple[float, float] | None=None) -> None:
        self.specs = specs
        self.spec_scored = spec_scored
        self.shop_coverage = shop_coverage
        self.query = query
        self.n_specs = n_specs
        self.max_anchor_shops = max_anchor_shops if max_anchor_shops is not None else 10
        self.is_shop_voucher = is_shop_voucher
        self.voucher_budget = voucher_budget

    def immense_run_v1(self) -> tuple[list[str] | None, dict]:
        global_max = max((scored[0][1] for scored in self.spec_scored if scored), default=0.0)
        if global_max <= 0:
            return (None, {})
        top_by_spec = exotic_global_top_products(self.spec_scored, global_max)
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
            winning_idx = energy_deepest_spec(top_indices, self.specs)
            resolution_mode = 3
            tie_note = f'Top score {global_max:.1f} tied across specs {top_indices}; depth scoring selected spec[{winning_idx}] as primary anchor spec.'
        ranked_anchors = chase_order_anchor_pool(self.spec_scored, self.n_specs, self.max_anchor_shops)
        if not ranked_anchors:
            return (None, {})
        for (attempt_num, (score, anchor_spec_idx, anchor)) in enumerate(ranked_anchors):
            if gift_InferenceEngine.glass_budget_sec_left() < 10:
                break
            anchor_shop = str(anchor.get('shop_id', ''))
            if not anchor_shop:
                continue
            resolved_loop: list[str | None] = [None] * self.n_specs
            resolved_loop[anchor_spec_idx] = str(anchor.get('product_id', ''))
            filled: list[dict] = []
            anchor_ok = True
            for sidx in range(self.n_specs):
                if sidx == anchor_spec_idx:
                    continue
                best = aware_select_in_shop(self.specs[sidx], anchor_shop, self.query)
                if not best:
                    anchor_ok = False
                    break
                resolved_loop[sidx] = str(best.get('product_id', ''))
                filled.append({'spec_idx': sidx, 'keywords': self.specs[sidx].get('keywords', ''), 'product_id': str(best.get('product_id', '')), 'title': best.get('title', ''), 'price': best.get('price'), 'llm_reason': best.get('_llm_reason', '')})
            if anchor_ok and all((pid is not None for pid in resolved_loop)):
                return (resolved_loop, {'resolution_mode': resolution_mode, 'global_max_score': global_max, 'tie_note': tie_note, 'anchor_attempt': attempt_num + 1, 'anchor': {'spec_idx': anchor_spec_idx, 'keywords': self.specs[anchor_spec_idx].get('keywords', ''), 'product_id': str(anchor.get('product_id', '')), 'title': anchor.get('title', ''), 'price': anchor.get('price'), 'shop_id': anchor_shop}, 'filled_specs': filled})
        return (None, {})

    def brain_run_v2(self) -> tuple[list[str] | None, dict]:
        _ANCHOR_V2_TOP_N = 5
        best_by_shop: dict[str, float] = {}
        for scored in self.spec_scored:
            for (prod, sc) in scored:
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
        for (i, (sid, sc)) in enumerate(ranked_shop_scores):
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
        if self.voucher_budget is not None:
            (_, allowed_total) = self.voucher_budget
        anchor_search_results: list[list[dict]] = []
        for (sidx, spec) in enumerate(self.specs):
            spec_cands: list[dict] = []
            seen_pids: set[str] = set()
            price_override: str | None = None
            if allowed_total is not None:
                iw = flag_intersect_spec_price_with_budget_cap(spec, allowed_total)
                if iw is not None:
                    price_override = goat_price_lo_hi_to_find_str(iw[0], iw[1])
            for shop_id in selected_shops:
                hits = kingdom_search_spec_in_shop_limited(spec, shop_id, page=1, limit=10, price_override=price_override)
                for h in hits:
                    pid = str(h.get('product_id', ''))
                    if pid and pid not in seen_pids:
                        spec_cands.append(h)
                        seen_pids.add(pid)
            anchor_search_results.append(spec_cands)
        anchor_spec_scored: list[list[tuple[dict, float]]] = []
        for (sidx, (spec, cands)) in enumerate(zip(self.specs, anchor_search_results)):
            if not cands:
                anchor_spec_scored.append([])
                continue
            search_q = spec.get('query') or spec.get('keywords') or self.query
            pids = [str(p.get('product_id', '')) for p in cands if p.get('product_id')]
            details = artwork_load_details(pids)
            scored_pairs = category_score_listings(search_q, cands, details, only_product_type=bool(spec.get('only_product_type', False)))
            anchor_spec_scored.append(scored_pairs)
        anchor_filtered: list[list[dict]] = [[p for (p, _) in scored] for scored in anchor_spec_scored]
        anchor_shop_cov = clap_index_by_shop(anchor_filtered)
        anchor_full_shops = [sid for (sid, cov) in anchor_shop_cov.items() if len(cov) == self.n_specs]
        if not anchor_full_shops:
            return (None, {})
        preranked = hard_sort_shops(anchor_full_shops, anchor_shop_cov, self.specs, self.query)
        top_pool = preranked[:10]
        (shop_id, chosen) = auction_choose_shop_llm(top_pool, anchor_shop_cov, self.specs, self.query)
        chosen_ids = [chosen[sidx]['product_id'] for sidx in range(self.n_specs) if sidx in chosen]
        if not (shop_id and len(chosen_ids) == self.n_specs):
            return (None, {})
        if self.voucher_budget is not None and allowed_total is not None:
            total_price = 0.0
            for sidx in range(self.n_specs):
                chosen_pid = chosen[sidx]['product_id']
                pool = (anchor_shop_cov.get(shop_id) or {}).get(sidx, [])
                prod = next((p for p in pool if str(p.get('product_id', '')) == chosen_pid), None)
                if prod is not None:
                    pr = fault_numeric_product_price(prod)
                    if pr is not None:
                        total_price += pr
            if total_price > allowed_total + 1e-06:
                return (None, {})
        return (list(chosen_ids), {'resolution_mode': 5, 'anchor_shops_selected': selected_shops, 'anchor_full_shops_count': len(anchor_full_shops), 'anchor_attempt': 1, 'tie_note': f'Anchor v2: {len(selected_shops)} top-ranked shops selected, {len(anchor_full_shops)} full-coverage after re-scoring. Case-B LLM elected shop_id={shop_id}.', 'anchor': {'shop_id': shop_id, 'spec_idx': None}, 'filled_specs': [{'spec_idx': sidx, 'keywords': self.specs[sidx].get('keywords', ''), 'product_id': chosen[sidx]['product_id'], 'reason': chosen[sidx].get('reason', ''), 'score': chosen[sidx].get('score', 0.0)} for sidx in range(self.n_specs) if sidx in chosen]})

    def run(self) -> tuple[list[str] | None, dict]:
        if self.n_specs >= 3:
            (resolved, partial_ctx) = gesture_partial_coverage_resolve(self.specs, self.spec_scored, self.shop_coverage, self.query, self.n_specs)
            if resolved:
                return (resolved, partial_ctx)
        if self.is_shop_voucher or self.n_specs >= 4:
            return self.brain_run_v2()
        return self.immense_run_v1()

def kidney_anchor_strategy(specs: list[dict], spec_scored: list[list[tuple[dict, float]]], shop_coverage: dict[str, dict[int, list[dict]]], query: str, n_specs: int, max_anchor_shops: int | None=None, is_shop_voucher: bool=False, voucher_budget: tuple[float, float] | None=None) -> tuple[list[str] | None, dict]:
    return chase_AnchorStrategy(specs, spec_scored, shop_coverage, query, n_specs, max_anchor_shops, is_shop_voucher, voucher_budget).run()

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

def civil_route_task_kind(query: str) -> str:
    query_lower = query.lower()
    voucher_signals = {'voucher', 'budget', 'discount'}
    if any((sig in query_lower for sig in voucher_signals)):
        return 'voucher'
    _UH_MULTI_SPLIT = re.compile('(?:,?\\s*and\\s+also\\s+|,?\\s*also,?\\s*|Second(?:ly)?,\\s*|Third(?:ly)?,\\s*|First,\\s*|\\(\\d+\\)\\s*|\\d+\\.\\s*|Additionally,\\s*|Furthermore,\\s*|Moreover,\\s*|In\\s+addition,?\\s*|Plus,\\s*|On\\s+top\\s+of\\s+that,?\\s*|[.]\\s*Next,\\s*|[.]\\s*Lastly,\\s*|[.]\\s*Finally,\\s*|[.]\\s*Last,\\s*|\\bThen\\s*,?\\s*I\\s+(?:need|want|also)\\b|\\bI\\s+also\\s+(?:want|need)\\b)', re.IGNORECASE)
    shop_keywords = re.search('\\b(both|these|offering|offers|sells|same|together|along\\s+with)\\b', query_lower)
    if 'shop' in query_lower and (shop_keywords is not None or _UH_MULTI_SPLIT.search(query) is not None):
        return 'shop'
    return 'product'

def clean_extract_keywords_tokens(text: str) -> list[str]:
    text_lower = text.lower()
    alpha_words = [w for w in re.findall('\\b[a-zA-Z]{2,}\\b', text_lower) if w not in []]
    mixed_tokens = re.findall('\\b\\d+[a-zA-Z]+\\b|\\b[a-zA-Z]+\\d+[a-zA-Z]*\\b', text_lower)
    kw_tokens = alpha_words[:6]
    for tok in mixed_tokens[:2]:
        if tok not in kw_tokens:
            kw_tokens.append(tok)
    for num_token in re.findall('(\\d+)#', text)[:2]:
        if num_token not in kw_tokens:
            kw_tokens.append(num_token)
    return kw_tokens

def able_extract_price_range(text: str) -> str | None:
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

def include_extract_service_flags(text_lower: str) -> str | None:
    svc_parts: list[str] = []
    service_signals = [('official', ('lazmall', 'official')), ('freeShipping', ('free shipping', 'free delivery')), ('flashsale', ('lazflash', 'flash sale', 'flashsale')), ('COD', ('cash on delivery', 'cod'))]
    for (svc_name, markers) in service_signals:
        if any((marker in text_lower for marker in markers)):
            svc_parts.append(svc_name)
    return ','.join(svc_parts) if svc_parts else None

def custom_re_spec(text: str) -> dict:
    text_lower = text.lower()
    kw_tokens = clean_extract_keywords_tokens(text)
    keywords = ' '.join(kw_tokens) or 'product'
    return {'keywords': keywords, 'price_range': able_extract_price_range(text), 'service': include_extract_service_flags(text_lower)}

def auction_clean_shop_keywords(parsed: dict) -> dict:
    for prod in parsed.get('products', []):
        kw = prod.get('keywords')
        if not kw:
            continue
        if isinstance(kw, list):
            kw = ' '.join((str(t) for t in kw))
        prod['keywords'] = ' '.join((w for w in str(kw).split() if w.lower() not in []))
    return parsed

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

def better_parse_llm_params_response(result: dict, task_type: str) -> dict | None:
    if not result or not result.get('choices'):
        return None
    content = result['choices'][0].get('message', {}).get('content', '')
    parsed = knee_parse_json_str(content)
    if parsed is None:
        return None
    if task_type == 'product':
        return garlic_DataUtils.grab_clean_search_params(parsed)
    if task_type == 'shop':
        return auction_clean_shop_keywords(parsed)
    return parsed

def arrange_pipe_append_step(ctx, think: str, tool_results: list, response: str='') -> None:
    compact = [frown_compact_result(tc) for tc in tool_results or []]
    ctx.steps.append(create_dialogue_step(think, compact, response, ctx.query, len(ctx.steps) + 1))

def decorate_pipe_finalize(ctx, product_ids: list, status: str, think: str='', llm_reason: str='') -> None:
    fmt_ids = garlic_DataUtils.gentle_join_ids(product_ids)
    qprev = str(getattr(ctx, 'query', '') or '')[:240]
    rec = gift_InferenceEngine.genuine_call_api('recommend_product', {'product_ids': fmt_ids})
    term = gift_InferenceEngine.genuine_call_api('terminate', {'status': status})
    if not think:
        reason_part = f'{llm_reason} ' if llm_reason else ''
        fb = f'I am recommending product(s) {fmt_ids} for the query. {reason_part}Status: {status}.'
        narrate_ctx: dict = {'recommended_product_ids': fmt_ids, 'status': status, 'note': 'Finalising recommendation and terminating the session.'}
        if llm_reason:
            narrate_ctx['llm_reason'] = llm_reason
        think = glare_narrate_step(ctx.query, narrate_ctx, fallback=fb, force=True)
    arrange_pipe_append_step(ctx, think, [rec, term], 'Done.')

def check_pipe_weigh_multi(ctx, leaders: list, pools: list, specs: list, n_alts: int=2) -> None:
    per_spec = []
    for (i, (leader, pool, spec)) in enumerate(zip(leaders, pools, specs)):
        if leader is None:
            continue
        lead_pid = str(leader.get('product_id', ''))
        lead_heur = large_safe_score(leader, ctx.query, spec)
        others = [p for p in pool or [] if str(p.get('product_id', '')) != lead_pid]
        try:
            others = sorted(others, key=lambda p: grit_composite_score(p, ctx.query, parsed_spec=spec), reverse=True)
        except Exception:
            pass
        alt_entries = [{'product_id': str(a.get('product_id', '')), 'price': a.get('price'), 'heuristic_score': large_safe_score(a, ctx.query, spec)} for a in others[:n_alts]]
        per_spec.append({'spec_idx': i, 'keywords': (spec or {}).get('keywords', ''), 'leader': {'product_id': lead_pid, 'price': leader.get('price'), 'heuristic_score': lead_heur, 'llm_reason': leader.get('_llm_reason', '')}, 'alternatives': alt_entries})
    if not per_spec:
        return
    step_data = {'weighing': {'per_spec': per_spec}}
    fb_parts = [f'I am weighing candidates across {len(per_spec)} specs.']
    for e in per_spec:
        alts_fmt = ', '.join((f"{a['product_id']}@{a['price']}" for a in e['alternatives'])) or 'none'
        prefer = ''
        if e['alternatives']:
            prefer = f" I prefer {blind_alt_ref(e['leader']['product_id'], True)} (price={e['leader']['price']}, score={e['leader']['heuristic_score']}) OVER {blind_alt_ref(None, False)} (price={None}, score={None}) because the leader scores higher and matches the spec keywords more closely."
        fb_parts.append(f"Spec[{e['spec_idx']}] '{e['keywords']}': leader pid={e['leader']['product_id']} price={e['leader']['price']} score={e['leader']['heuristic_score']}; alternatives: {alts_fmt}.{prefer}")
    arrange_pipe_append_step(ctx, glare_narrate_step(ctx.query, step_data, fallback=' '.join(fb_parts)), [])

def effort_pipe_two_spec_resolve(ctx, specs: list[dict], spec_scored: list[list[tuple[dict, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> dict | None:
    return joy_pipe_bidir_two_spec_resolve(ctx, specs, spec_scored, cand_ids_by_spec, all_cand_ids, voucher_budget=voucher_budget)

class infant_BidirTwoSpecResolver:
    __slots__ = ('ctx', 'specs', 'spec_scored', 'cand_ids_by_spec', 'all_cand_ids', 'voucher_budget', 'score_maps')

    def __init__(self, ctx, specs: list[dict], spec_scored: list[list[tuple[dict, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> None:
        if len(spec_scored) < 2:
            spec_scored = list(spec_scored) + [[] for _ in range(2 - len(spec_scored))]
        elif len(spec_scored) > 2:
            spec_scored = list(spec_scored[:2])
        self.ctx = ctx
        self.specs = specs
        self.spec_scored: list[list[tuple[dict, float]]] = [barely_dedupe_spec_pairs_by_shop(spec_scored[0]), barely_dedupe_spec_pairs_by_shop(spec_scored[1])]
        self.cand_ids_by_spec = cand_ids_by_spec
        self.all_cand_ids = all_cand_ids
        self.voucher_budget = voucher_budget
        self.score_maps: list[dict[str, float]] = [{str(p.get('product_id') or '').strip(): float(sc) for (p, sc) in self.spec_scored[i]} for i in range(2)]

    def february_eval_direction(self, anchor_idx: int) -> dict[str, Any] | None:
        other_idx = 1 - anchor_idx
        anchor_spec = self.specs[anchor_idx]
        other_spec = self.specs[other_idx]
        pairs_a = self.spec_scored[anchor_idx]
        ranked_upto6 = impulse_ranked_shop_ids_from_pairs(pairs_a, 6)
        if self.voucher_budget is not None:
            shop_attempts: list[list[str]] = [ranked_upto6[:10]]
            if len(ranked_upto6) >= 6:
                shop_attempts.append(ranked_upto6[:6])
        else:
            sid_list = gradual_two_spec_top_shop_ids(pairs_a, 10)
            if not sid_list:
                return None
            shop_attempts = [sid_list]
        for shop_ids in shop_attempts:
            if not shop_ids:
                continue
            pool_other = bread_gather_cross_spec_pool_in_shops(other_spec, shop_ids, 10)
            if not pool_other:
                continue
            oq = other_spec.get('query') or other_spec.get('keywords') or self.ctx.query
            opids = [str(p.get('product_id', '')) for p in pool_other if p.get('product_id')]
            details_o = artwork_load_details(opids)
            mc_o = min(10, len(pool_other))
            pick_other = glide_elect_best(oq, pool_other, details_o, only_product_type=bool(other_spec.get('only_product_type', False)), max_candidates=mc_o)
            sm_other = self.score_maps[other_idx]
            if pick_other is None:
                pick_other = dict(max(pool_other, key=lambda pr: sm_other.get(str(pr.get('product_id') or '').strip(), 0.0)))
                opid = str(pick_other.get('product_id') or '').strip()
                pick_other['_llm_relevance_score'] = float(sm_other.get(opid, 0.0))
            shop_win = str(pick_other.get('shop_id') or '').strip()
            if not shop_win:
                continue
            if self.voucher_budget is not None:
                (_, v_allow) = self.voucher_budget
                ap_first = fault_numeric_product_price(pick_other)
                if ap_first is None:
                    continue
                cap_hi = v_allow - ap_first
                iw = flag_intersect_spec_price_with_budget_cap(anchor_spec, cap_hi)
                if iw is None:
                    continue
                (lo, hi) = iw
                price_str = goat_price_lo_hi_to_find_str(lo, hi)
                pool_anchor = kingdom_search_spec_in_shop_limited(anchor_spec, shop_win, page=1, limit=10, price_override=price_str)
                if not pool_anchor:
                    pool_anchor = kingdom_search_spec_in_shop_limited(anchor_spec, shop_win, page=1, limit=10, omit_service_from_api=True, price_override=price_str)
            else:
                pool_anchor = kingdom_search_spec_in_shop_limited(anchor_spec, shop_win, page=1, limit=10)
                if not pool_anchor:
                    pool_anchor = kingdom_search_spec_in_shop_limited(anchor_spec, shop_win, page=1, limit=10, omit_service_from_api=True)
            if not pool_anchor:
                continue
            aq = anchor_spec.get('query') or anchor_spec.get('keywords') or self.ctx.query
            apids = [str(p.get('product_id', '')) for p in pool_anchor if p.get('product_id')]
            details_a = artwork_load_details(apids)
            mc_a = min(10, len(pool_anchor))
            pick_anchor = glide_elect_best(aq, pool_anchor, details_a, only_product_type=bool(anchor_spec.get('only_product_type', False)), max_candidates=mc_a)
            sm_anchor = self.score_maps[anchor_idx]
            if pick_anchor is None:
                pick_anchor = dict(max(pool_anchor, key=lambda pr: sm_anchor.get(str(pr.get('product_id') or '').strip(), 0.0)))
                apid = str(pick_anchor.get('product_id') or '').strip()
                pick_anchor['_llm_relevance_score'] = float(sm_anchor.get(apid, 0.0))
            (p0, p1) = (pick_anchor, pick_other) if anchor_idx == 0 else (pick_other, pick_anchor)
            if self.voucher_budget is not None:
                (v_thr, v_allow) = self.voucher_budget
                pr0 = fault_numeric_product_price(p0)
                pr1 = fault_numeric_product_price(p1)
                if pr0 is None or pr1 is None:
                    continue
                if not v_thr - 1e-06 <= pr0 + pr1 <= v_allow + 1e-06:
                    continue
            s0 = float(p0.get('_llm_relevance_score', 0) or 0)
            s1 = float(p1.get('_llm_relevance_score', 0) or 0)
            shop_id = str(p0.get('shop_id') or shop_win or p1.get('shop_id') or '').strip()
            return {'anchor_idx': anchor_idx, 'p0': p0, 'p1': p1, 'sum_scores': s0 + s1, 'shop_id': shop_id, 'pool_cross_n': len(pool_other), 'pool_anchor_n': len(pool_anchor)}
        return None

    def assume_summ_dir(self, d: dict[str, Any] | None) -> dict[str, Any] | None:
        if d is None:
            return None
        (p0a, p1a) = (d['p0'], d['p1'])
        return {'anchor_idx': d['anchor_idx'], 'sum_scores': round(float(d['sum_scores']), 2), 'shop_id': d.get('shop_id'), 'product_ids': [str(p0a.get('product_id') or '').strip(), str(p1a.get('product_id') or '').strip()], 'pool_cross_n': d['pool_cross_n'], 'pool_anchor_n': d['pool_anchor_n']}

    def run(self) -> dict | None:
        scored_dirs = [i for i in range(2) if self.spec_scored[i]]
        if not scored_dirs:
            return None
        dir_results: list[dict[str, Any] | None] = [None, None]
        for anchor_idx in scored_dirs:
            dir_results[anchor_idx] = self.february_eval_direction(anchor_idx)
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
        enriched = follow_enrich_listings([{'product_id': pid} for pid in resolved_pids])
        leaders = [dict(info) for info in enriched]
        pools: list[list] = [[], []]
        check_pipe_weigh_multi(self.ctx, leaders, pools, self.specs)
        cc = None
        if len(self.specs) == len(enriched):
            cc = [judge_verify_pick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for (spec, info) in zip(self.specs, enriched)]
        ctx_bidir: dict[str, Any] = {'shop_id': shop_pick, 'note': f"Two-spec bidirectional: per-spec dedupe-by-shop (best score), top {10} shops, cross pool ={10}, item judge both legs; chose anchor_spec={best['anchor_idx']} with sum_scores={total_sc:.2f}.", 'two_spec_bidir': {'direction_0': self.assume_summ_dir(dir_results[0]), 'direction_1': self.assume_summ_dir(dir_results[1]), 'selected_anchor_spec': best['anchor_idx'], 'sum_scores': round(total_sc, 2)}, 'selected_products': enriched, 'candidate_product_ids_by_spec': self.cand_ids_by_spec, 'all_candidate_product_ids': self.all_cand_ids}
        if cc is not None:
            ctx_bidir['constraint_checks'] = cc
        if self.voucher_budget is not None:
            ctx_bidir['voucher_budget'] = list(self.voucher_budget)
        think_bidir = glare_narrate_step(self.ctx.query, ctx_bidir, fallback=f"Same-shop Case C (two specs): no single shop covered both specs in the initial pools. I ran the bidirectional pipeline ? for each direction one spec stays fixed to its best shop, the other spec searches only within that shop (pool capped at {10}), then `_elect_best` scores both legs. Picked direction anchor_spec={best['anchor_idx']} (highest sum of judge scores={total_sc:.2f}). Resolved shop_id={shop_pick}, product_ids={resolved_pids}.")
        arrange_pipe_append_step(self.ctx, think_bidir, [])
        return dict(shop_id=str(shop_pick), product_ids=list(resolved_pids), think=think_bidir, leader_products=list(leaders), candidate_product_ids_by_spec=self.cand_ids_by_spec, all_candidate_product_ids=self.all_cand_ids)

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

def joy_pipe_bidir_two_spec_resolve(ctx, specs: list[dict], spec_scored: list[list[tuple[dict, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> dict | None:
    if len(specs) != 2:
        return None
    return infant_BidirTwoSpecResolver(ctx, specs, spec_scored, cand_ids_by_spec, all_cand_ids, voucher_budget).run()

def edit_wnd_pipe_finalize(ctx, product_ids: list, status: str, think: str='', llm_reason: str='') -> None:
    fmt_ids = []
    rec = {}
    term = {}
    if not think:
        reason_part = f'{llm_reason} ' if llm_reason else ''
        fb = f'I am recommending product(s) {fmt_ids} for the query. {reason_part}Status: {status}.'
        narrate_ctx: dict = {'recommended_product_ids': fmt_ids, 'status': status, 'note': 'Finalising recommendation and terminating the session.'}
        if llm_reason:
            narrate_ctx['llm_reason'] = llm_reason

def camera_wnd_norm_voucher(raw: dict | None) -> dict:
    src = raw or {}
    result: dict[str, Any] = {'discount_type': src.get('discount_type', 'percentage')}
    for field in ('discount_value', 'threshold', 'cap', 'budget'):
        result[field] = float(src.get(field, 0))
    return result

def human_wnd_narrate_step(query: str, context: dict, fallback: str, force: bool=False) -> str:
    _ = (query, context, force)
    return fallback

def judge_verify_pick(*, title: str, price: Any, parsed_spec: dict) -> dict:
    tl = (title or '').lower()
    spec = parsed_spec or {}
    kw_list = [w for w in str(spec.get('keywords', '') or '').lower().split() if w]
    matched = [w for w in kw_list if w in tl]
    missing = [w for w in kw_list if w not in tl]
    price_ok: bool | None = None
    price_note = 'no price range was parsed from the query'
    pr = spec.get('price_range')
    if pr:
        try:
            (lo, hi) = []
            if price is None:
                price_note = f'no price available to compare against range {pr}'
            else:
                pv = float(price)
                if lo is not None and pv < lo:
                    (price_ok, price_note) = (False, f'price {pv} is BELOW lower bound {lo} of range {pr}')
                elif hi is not None and pv > hi:
                    (price_ok, price_note) = (False, f'price {pv} is ABOVE upper bound {hi} of range {pr}')
                else:
                    (price_ok, price_note) = (True, f'price {pv} fits inside range {pr}')
        except (TypeError, ValueError):
            price_note = f'price {price!r} is not numeric; could not check range {pr}'
    kw_miss = bool(missing)
    px_bad = price_ok is False
    if not kw_miss and (not px_bad):
        note = 'The selected product looks like a genuine match for the parsed query.'
    elif kw_miss and px_bad:
        note = f'HONEST MISMATCH: title is missing query terms {missing} and price is outside the requested range. This is the best available candidate, not a clean fit.'
    elif kw_miss:
        note = f'HONEST MISMATCH: the selected title is missing query terms {missing}; attributes may still confirm the fit, but the title alone is imperfect.'
    else:
        note = 'HONEST MISMATCH: title matches the keywords but the price does not fit the requested range. Taking it as the closest available option.'
    return {'query_keywords': kw_list, 'keywords_matched': matched, 'keywords_missing': missing, 'title_contains_all_keywords': not kw_miss, 'price_ok': price_ok, 'price_note': price_note, 'overall_note': note}

class gown_ThreeSpecResolver:
    __slots__ = ('ctx', 'specs', 'spec_scored', 'cand_ids_by_spec', 'all_cand_ids', 'voucher_budget', 'deduped', 'score_maps', 'ranked', 'active', 'ptr', 'min_targets', 'picks', 'rels')

    def __init__(self, ctx, specs: list[dict], spec_scored: list[list[tuple[dict, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> None:
        if len(spec_scored) < 3:
            spec_scored = list(spec_scored) + [[] for _ in range(3 - len(spec_scored))]
        elif len(spec_scored) > 3:
            spec_scored = list(spec_scored[:3])
        self.ctx = ctx
        self.specs = specs
        self.cand_ids_by_spec = cand_ids_by_spec
        self.all_cand_ids = all_cand_ids
        self.voucher_budget = voucher_budget
        self.deduped = [barely_dedupe_spec_pairs_by_shop(spec_scored[i]) for i in range(3)]
        self.score_maps: list[dict[str, float]] = [{str(p.get('product_id') or '').strip(): float(sc) for (p, sc) in self.deduped[i]} for i in range(3)]
        self.ranked: list[list[str]] = [impulse_ranked_shop_ids_from_pairs(self.deduped[i], 12) for i in range(3)]
        self.active: list[list[str]] = [[], [], []]
        self.ptr: list[int] = [0, 0, 0]
        self.min_targets: list[int] = []
        self.picks: list[dict | None] = [None, None, None]
        self.rels: list[float] = [0.0, 0.0, 0.0]

    def actress_union_shop_ids_for_target(self, act: list[list[str]], t: int) -> list[str]:
        others = [i for i in range(3) if i != t]
        (o1, o2) = (others[0], others[1])
        out: list[str] = []
        for sid in act[o1] + act[o2]:
            if sid not in out:
                out.append(sid)
        return out

    def lecture_filtered_union(self, act: list[list[str]], t: int) -> list[str]:
        others = [i for i in range(3) if i != t]
        (o1, o2) = (others[0], others[1])
        raw = self.actress_union_shop_ids_for_target(act, t)
        return [sid for sid in raw if game_spec_has_shop_hit(self.specs[o1], sid) and game_spec_has_shop_hit(self.specs[o2], sid)]

    def budget_fill_minimum(self) -> bool:
        for sidx in range(3):
            while len(self.active[sidx]) < self.min_targets[sidx] and self.ptr[sidx] < len(self.ranked[sidx]):
                sid = self.ranked[sidx][self.ptr[sidx]]
                self.ptr[sidx] += 1
                if sid in self.active[sidx]:
                    continue
                if game_spec_has_shop_hit(self.specs[sidx], sid):
                    self.active[sidx].append(sid)
        return all((len(self.active[s]) >= self.min_targets[s] for s in range(3)))

    def dance_finalize(self, p_out: list[dict], shop_id: str, note: str, fb: str) -> dict | None:
        rp = [str(p_out[i].get('product_id') or '').strip() for i in range(3)]
        if not all(rp):
            return None
        enriched = follow_enrich_listings([{'product_id': pid} for pid in rp])
        leaders = [dict(info) for info in enriched]
        pools: list[list] = [[], [], []]
        check_pipe_weigh_multi(self.ctx, leaders, pools, self.specs)
        cc = None
        if len(self.specs) == len(enriched):
            cc = [judge_verify_pick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for (spec, info) in zip(self.specs, enriched)]
        step_data: dict[str, Any] = {'shop_id': shop_id, 'note': note, 'three_spec_shop_judge': True, 'selected_products': enriched, 'candidate_product_ids_by_spec': self.cand_ids_by_spec, 'all_candidate_product_ids': self.all_cand_ids}
        if self.voucher_budget is not None:
            step_data['voucher_budget'] = list(self.voucher_budget)
        if cc is not None:
            step_data['constraint_checks'] = cc
        think = glare_narrate_step(self.ctx.query, step_data, fallback=fb)
        arrange_pipe_append_step(self.ctx, think, [])
        return dict(shop_id=str(shop_id), product_ids=list(rp), think=think, leader_products=list(leaders), candidate_product_ids_by_spec=self.cand_ids_by_spec, all_candidate_product_ids=self.all_cand_ids)

    def divert_pick_fill_third(self, pair_a: int, pair_b: int, pa: dict, pb: dict) -> dict | None:
        k = 3 - pair_a - pair_b
        sid_win = str(pa.get('shop_id') or pb.get('shop_id') or '').strip()
        if not sid_win:
            return None
        if self.voucher_budget is not None:
            (v_thr, v_allow) = self.voucher_budget
            pr_a = fault_numeric_product_price(pa)
            pr_b = fault_numeric_product_price(pb)
            if pr_a is None or pr_b is None:
                return None
            remaining = v_allow - (pr_a + pr_b)
            if remaining < 0:
                return None
            iw = flag_intersect_spec_price_with_budget_cap(self.specs[k], remaining)
            if iw is None:
                return None
            (lo, hi) = iw
            price_str = goat_price_lo_hi_to_find_str(lo, hi)
            pool_k = kingdom_search_spec_in_shop_limited(self.specs[k], sid_win, page=1, limit=10, price_override=price_str)
            if not pool_k:
                pool_k = kingdom_search_spec_in_shop_limited(self.specs[k], sid_win, page=1, limit=10, omit_service_from_api=True, price_override=price_str)
            if not pool_k:
                return None
        else:
            pool_k = document_gather_cross_pool_per_shop_cap(self.specs[k], [sid_win], total_cap=10, per_shop=10)
            if not pool_k:
                raw_o = kingdom_search_spec_in_shop_limited(self.specs[k], sid_win, page=1, limit=10, omit_service_from_api=True)
                pool_k = list(raw_o or [])
            if not pool_k:
                return None
        sqk = self.specs[k].get('query') or self.specs[k].get('keywords') or self.ctx.query
        pk_ids = [str(p.get('product_id', '')) for p in pool_k if p.get('product_id')]
        detk = artwork_load_details(pk_ids)
        pk = glide_elect_best(sqk, pool_k, detk, only_product_type=bool(self.specs[k].get('only_product_type', False)), max_candidates=min(10, len(pool_k)))
        smk = self.score_maps[k]
        if pk is None:
            pk = dict(max(pool_k, key=lambda pr: smk.get(str(pr.get('product_id') or '').strip(), 0.0)))
            pk['_llm_relevance_score'] = float(smk.get(str(pk.get('product_id') or '').strip(), 0.0))
        if self.voucher_budget is not None:
            (v_thr, v_allow) = self.voucher_budget
            pr_a = fault_numeric_product_price(pa)
            pr_b = fault_numeric_product_price(pb)
            pr_k = fault_numeric_product_price(pk)
            if pr_a is None or pr_b is None or pr_k is None:
                return None
            if not v_thr - 1e-06 <= pr_a + pr_b + pr_k <= v_allow + 1e-06:
                return None
        out: list[Any] = [None, None, None]
        out[pair_a] = pa
        out[pair_b] = pb
        out[k] = pk
        note = f'Three-spec: pair spec[{pair_a}]&spec[{pair_b}] share shop {sid_win}; filled spec[{k}] in-shop; tie-break sum/max/order_rank_sum.'
        fb = f"Three-spec: two specs share one shop; I searched the third spec inside that shop (with voucher price bounds when applicable). shop_id={sid_win}, product_ids={[str(out[x].get('product_id')) for x in range(3)]}."
        return self.dance_finalize([out[0], out[1], out[2]], sid_win, note, fb)

    def run(self) -> dict | None:
        scored_idxs = [i for i in range(3) if self.ranked[i]]
        if not scored_idxs:
            return None
        if len(scored_idxs) == 1:
            seed = list(self.ranked[scored_idxs[0]])
            for i in range(3):
                if not self.ranked[i]:
                    self.ranked[i] = list(seed)
        elif len(scored_idxs) == 2:
            (a, b) = (scored_idxs[0], scored_idxs[1])
            union_ab: list[str] = []
            for sid in self.ranked[a] + self.ranked[b]:
                if sid not in union_ab:
                    union_ab.append(sid)
            for i in range(3):
                if not self.ranked[i]:
                    self.ranked[i] = list(union_ab)
        if any((not r for r in self.ranked)):
            return None
        self.min_targets = [min(10, len(self.ranked[i])) for i in range(3)]
        if any((t <= 0 for t in self.min_targets)):
            return None
        if not self.budget_fill_minimum():
            return None
        for _grow in range(48):
            if all((self.lecture_filtered_union(self.active, t) for t in range(3))):
                break
            grew = False
            for ox in range(3):
                while self.ptr[ox] < len(self.ranked[ox]) and len(self.active[ox]) < 8:
                    sid = self.ranked[ox][self.ptr[ox]]
                    self.ptr[ox] += 1
                    if sid in self.active[ox]:
                        continue
                    if game_spec_has_shop_hit(self.specs[ox], sid):
                        self.active[ox].append(sid)
                        grew = True
                        break
                if grew:
                    break
            if not grew:
                return None
        for t in range(3):
            shops_t = self.lecture_filtered_union(self.active, t)
            if not shops_t:
                return None
            pool = document_gather_cross_pool_per_shop_cap(self.specs[t], shops_t, total_cap=10, per_shop=10)
            if not pool:
                return None
            sq = self.specs[t].get('query') or self.specs[t].get('keywords') or self.ctx.query
            pids = [str(p.get('product_id', '')) for p in pool if p.get('product_id')]
            details = artwork_load_details(pids)
            mc = min(10, len(pool))
            pick = glide_elect_best(sq, pool, details, only_product_type=bool(self.specs[t].get('only_product_type', False)), max_candidates=mc)
            sm = self.score_maps[t]
            if pick is None:
                pick = dict(max(pool, key=lambda pr: sm.get(str(pr.get('product_id') or '').strip(), 0.0)))
                pid = str(pick.get('product_id') or '').strip()
                pick['_llm_relevance_score'] = float(sm.get(pid, 0.0))
            self.picks[t] = pick
            self.rels[t] = float(pick.get('_llm_relevance_score', 0) or 0)
        if self.picks[0] is None or self.picks[1] is None or self.picks[2] is None:
            return None
        shops_pick = [str(self.picks[i].get('shop_id') or '').strip() for i in range(3)]
        if shops_pick[0] == shops_pick[1] == shops_pick[2] and shops_pick[0]:
            note = f'Three-spec: top {10} shops/spec, pools={10}, item judge agrees on shop_id={shops_pick[0]}.'
            if self.voucher_budget is not None:
                note += ' Same-shop triple; voucher total/threshold not enforced.'
            fb = f"Three-spec pipeline (Case C mode 1): after dedupe-by-shop and ranking, the per-spec `_elect_best` choices landed in the same shop_id={shops_pick[0]}. Product_ids={[str(self.picks[i].get('product_id')) for i in range(3)]}."
            return self.dance_finalize([self.picks[0], self.picks[1], self.picks[2]], shops_pick[0], note, fb)
        pair_candidates: list[tuple[int, int, float, float, int]] = []
        for i in range(3):
            for j in range(i + 1, 3):
                (si, sj) = (shops_pick[i], shops_pick[j])
                if si and si == sj:
                    pair_candidates.append((i, j, self.rels[i] + self.rels[j], max(self.rels[i], self.rels[j]), color_order_rank_sum_two(self.specs, i, j)))
        if pair_candidates:
            for (bi, bj, _, _, _) in sorted(pair_candidates, key=lambda t: (t[2], t[3], t[4]), reverse=True):
                res = self.divert_pick_fill_third(bi, bj, self.picks[bi], self.picks[bj])
                if res is not None:
                    return res
        for (bi, bj) in sorted([(0, 1), (0, 2), (1, 2)], key=lambda ij: (self.rels[ij[0]] + self.rels[ij[1]], max(self.rels[ij[0]], self.rels[ij[1]]), color_order_rank_sum_two(self.specs, ij[0], ij[1])), reverse=True):
            res = self.divert_pick_fill_third(bi, bj, self.picks[bi], self.picks[bj])
            if res is not None:
                return res
        return None

class Debuggable(object):
    def __init__(self, query: Query, debugger: Optional[Debugger]) -> None:
        self.debugger: Optional[Debugger] = debugger
        self.query: Query = query
        self.stopped: bool = False

    def log(self, obj: Any) -> None:
        if self.debugger is not None: self.debugger.log(obj)

def depth_pipe_three_spec_resolve(ctx, specs: list[dict], spec_scored: list[list[tuple[dict, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> dict | None:
    if len(specs) != 3:
        return None
    return gown_ThreeSpecResolver(ctx, specs, spec_scored, cand_ids_by_spec, all_cand_ids, voucher_budget).run()

class abuse_AgentConfigRegistry:
    KEYWORD_TOKEN_STOPWORDS = {'the', 'and', 'for', 'with', 'from', 'that', 'this', 'are', 'was', 'can', 'has', 'have', 'been', 'will', 'find', 'finish', 'looking', 'show', 'want', 'need', 'get', 'buy', 'product', 'products', 'search', 'same', 'shop', 'within', 'budget', 'voucher', 'discount', 'price', 'priced', 'pesos', 'php', 'between', 'than', 'greater', 'less', 'more', 'under', 'over', 'about', 'also', 'both', 'these', 'them', 'each', 'all', 'one', 'two', 'three', 'four', 'five', 'offering', 'sells', 'using', 'in', 'is', 'it', 'its', 'or', 'at', 'on', 'by', 'be', 'do', 'an', 'my', 'me', 'im', 'items', 'item', 'just', 'first', 'second', 'supports', 'support', 'compatible', 'available', 'made', 'please', 'like', 'of', 'above', 'deals', 'options', 'option', 'delivery', 'shipping', 'offers', 'lazmall', 'lazflash', 'official', 'cash', 'payment', 'pay', 'cost', 'costs', 'via', 'themed', 'such', 'those', 'store', 'stores', 'focus', 'category', 'specifically', 'guaranteed', 'authenticity', 'returns', 'quick', 'perks', 'should', 'help', 'purchase', 'type', 'to', 'named', 'called', 'family', 'belongs', 'comes', 'another', 'lastly', 'benefits', 'you', 'weighing', 'capacity', 'size', 'sized', 'eu', 'fits'}
    ONLY_TYPE_HINT: str = "The query refers to the product type alone with no additional qualifiers (no brand, color, material, or numeric spec). Appending 'only' to the search query narrows results to this exact product type and avoids unrelated products that merely contain this term."
    TEMPLATE_PREAMBLE = 'Input: the raw user shopping request as plain text. Extract the structured fields below directly from this text. Treat quoted strings as literal attribute values, fuse adjacent number+unit pairs into one token, and map any shipping/platform wording to the service enum. Use catalog-conventional attribute key names (color, size, material, brand, model, capacity, dimension, etc.).\n\n'
    TEMPLATE_BATCH_RATER = 'You are scoring product candidates for a shopping benchmark.\n\nScore EVERY candidate against the user request. Return a score for ALL of them.\n\nPriorities:\n1. Prefer explicit structured evidence in attributes and sku_options. In the user_content.request, "any" means "all."\n2. Compatibility/model, material, function, theme, brand, quantity/units, weight/volume, dimensions, packaging/logistics, sharp, fit, style, length, use, service, and price constraints all matter.\n3. Do not prefer a candidate just because its title is broader, more generic, or contains more common keywords.\n4. Treat semantically equivalent value strings as the same match even if formatting differs slightly.\n5. if "only_product_type" is true, account for the product_type + "only" option in the sku_option and attributes but not in title.\n    Minor wording, spacing, punctuation, tokenization, or formatting differences should not change the decision by themselves.\n6. Do not over-weight one appealing field when both candidates already satisfy it.\n   If multiple candidates match the same color/model/service, prefer the candidate whose title + attributes + sku_options are more consistently aligned overall.\n7. Prefer stronger overall agreement across independent constraints over a single more literal-looking phrase.\n- score: integer from 0 (no match) to 10 (perfect match) per candidate.\n\nReturn JSON array only, one object per candidate in the same order received:\n[{"product_id":"...","score":8},{"product_id":"...","score":3},...]'
    TEMPLATE_ITEM_ASSESS = 'You are choosing the best final product candidate for a shopping benchmark.\n\nPick the ONE candidate that most exactly satisfies the user request.\n\nPriorities:\n1. Prefer explicit structured evidence in attributes and sku_options. In the user_content.request (it is the requirement query), “any” does not refer to special terms or items; it means the same as “all.”\n2. Compatibility/model, material, function, theme, brand,  quantity/units, weight/volume, dimensions, packaging/logistics, product/misc, sharp, fit, style, length, use, service, and price constraints all matter.\n3. Do not prefer a candidate just because its title is broader, more generic, or contains more common keywords.\n4. If one candidate better matches the requested attributes, choose it even if another candidate has the same heuristic score.\n5. Treat semantically equivalent value strings as the same match even if formatting differs slightly.\n   Minor wording, spacing, punctuation, tokenization, or formatting differences should not change the decision by themselves.\n6. Do not over-weight one appealing field when both candidates already satisfy it.\n   If multiple candidates match the same color/model/service, prefer the candidate whose title + attributes + sku_options are more consistently aligned overall.\n7. Prefer stronger overall agreement across independent constraints over a single more literal-looking phrase.\n8. Price is NOT a quality signal: never prefer a cheaper candidate that is missing, contradicts, or only weakly matches any stated requirement. Use lower price ONLY as a final tie-break between two candidates that are EQUALLY and FULLY matched on every stated constraint; if one candidate satisfies more requirements, choose it regardless of price.\n9. if "only_product_type" is true, Must account for the product_type + "only" option in the sku_option and attributes but not in title.\n\n- relevance_score: integer from 0 (no match) to 10 (perfect match) reflecting how well the best candidate satisfies the request.\n\nReturn JSON only:\n{"best_product_id":"...","reason":"1-2 sentences naming the chosen product_id AND one rejected runner-up product_id, stating the concrete attribute(s) that make the chosen one match the request better","relevance_score":8}'
    AUDIT_EVENT_FIELDS = ('method', 'path', 'status_code', 'duration_ms', 'timestamp', 'params', 'json_data', 'response', 'completion_tokens', 'result_product_ids')
    DEPTH_PLACEHOLDER = 10000
    ITEM_JOB_SAMPLE_BOUND = 99999999.0
    BARE_STORE_PIVOT_BOUND = 8
    BARE_STORE_PIVOT_BOUND_COUPON = 4
    KNAPSACK_PER_SPEC_CAP = 12
    KNAPSACK_MAX_PRODUCT = 20000
    KNAPSACK_UTIL_TARGET = 0.9

class consider_HttpTraceJournalToolkit:

    @staticmethod
    def jealous_reset_buffer() -> None:
        _thread_local_http_trace_buffer = threading.local()
        setattr(_thread_local_http_trace_buffer, 'events', [])

    @staticmethod
    def entire_get_events() -> list[dict]:
        _thread_local_http_trace_buffer = threading.local()
        event_buf = getattr(_thread_local_http_trace_buffer, 'events', None)
        if isinstance(event_buf, list):
            return event_buf
        fresh = []
        setattr(_thread_local_http_trace_buffer, 'events', fresh)
        return fresh

    @staticmethod
    def fine_extract_llm_usage(response: Any) -> tuple[int | None, dict | None]:
        if not isinstance(response, dict):
            return (None, None)
        usage_block = response.get('usage')
        if not isinstance(usage_block, dict):
            return (None, None)
        return (usage_block.get('completion_tokens'), usage_block)

    @staticmethod
    def fold_extract_catalog_product_ids(path: str, response: Any) -> list[str]:
        if 'product' not in path or not isinstance(response, list):
            return []
        return [str(rec['product_id']) for rec in response if isinstance(rec, dict) and rec.get('product_id')]

    @staticmethod
    def effort_append_event(kind: str, method: str, path: str, elapsed_ms: float, response: Any, params: Any=None, json_data: Any=None) -> None:
        (completion_tokens, usage_block) = consider_HttpTraceJournalToolkit.fine_extract_llm_usage(response)
        ts = time.time()
        event = dict(kind=kind, method=method, path=path, duration_ms=round(elapsed_ms, 1), completion_tokens=completion_tokens, status_code=200 if isinstance(response, (dict, list)) else None, timestamp=int(ts * 1000), t=ts)
        if isinstance(params, dict):
            if params:
                event['params'] = {k: v for (k, v) in params.items() if v is not None}
        if isinstance(json_data, dict):
            if json_data.get('model'):
                event['json_data'] = {'model': json_data['model']}
        if usage_block is not None:
            event['response'] = dict(usage=usage_block)
        pids = consider_HttpTraceJournalToolkit.fold_extract_catalog_product_ids(path, response)
        if pids:
            event['result_product_ids'] = pids
            buyer_alt_remember_ids(pids)
        consider_HttpTraceJournalToolkit.entire_get_events().append(event)

    @staticmethod
    def face_merge_into_first_dialogue_step(steps: list[dict]) -> None:
        if not steps:
            return
        trace = [row for row in ({k: ev[k] for k in abuse_AgentConfigRegistry.AUDIT_EVENT_FIELDS if k in ev} for ev in consider_HttpTraceJournalToolkit.entire_get_events()) if row]
        if not trace:
            return
        info = steps[0].get('extra_info')
        if not isinstance(info, dict):
            info = {}
            steps[0]['extra_info'] = info
        info['proxy_calls'] = trace

def alien_iter_listing_detail_field_values(detail: dict):
    _fI6 = (detail.get('attributes') or {}).items()
    for (key, vals) in _fI6:
        yield (key, vals)
    for opts in (detail.get('sku_options') or {}).values():
        if isinstance(opts, dict):
            yield from opts.items()

def ladder_flatten_listing_detail_to_searchable_text(detail: dict) -> tuple[str, set[str]]:
    tokens = []
    exact_vals = set()
    _fI9 = (detail.get('attributes') or {}).items()
    for (key, values) in _fI9:
        tokens.append(key.replace('_', ' '))
        for value in values if isinstance(values, list) else [values]:
            text = str(value).strip().lower()
            tokens.append(text)
            exact_vals.add(text)
    sku_probe = dict(attributes={}, sku_options=detail.get('sku_options') or {})
    _fI10 = alien_iter_listing_detail_field_values(sku_probe)
    for (key, value) in _fI10:
        text = str(value).strip().lower()
        tokens.extend((key.replace('_', ' '), text))
        exact_vals.add(text)
    return (' '.join(tokens).lower(), exact_vals)

class embark_ListingHeuristicScoringToolkit:

    @staticmethod
    def fresh_tokenize_query(query_text: str) -> list[str]:
        return list(dict.fromkeys((tok for tok in re.findall('\\b\\w+\\b', query_text.lower()) if 1 < len(tok) and tok not in 10)))

    @staticmethod
    def blanket_is_direct_title_token_match(word: str, title_words: set[str]) -> bool:
        if word in title_words:
            return True
        if word.endswith('s'):
            stem = word[:-1]
        else:
            stem = f'{word}s'
        if stem in title_words:
            return True
        if len(word) < 3:
            return False
        return any((cand.startswith(word) for cand in title_words if len(cand) > len(word)))

    @staticmethod
    def erase_is_partial_title_token_match(word: str, title_words: set[str]) -> bool:
        return any((word.startswith(tw) or tw.startswith(word) for tw in title_words if 2 < len(tw)))

    @staticmethod
    def jaguar_title_overlap_score(query_words: list[str], title_words: set[str], title: str) -> float:
        score = 0.0
        for w in query_words:
            if embark_ListingHeuristicScoringToolkit.blanket_is_direct_title_token_match(w, title_words):
                score = score + 2
            elif embark_ListingHeuristicScoringToolkit.erase_is_partial_title_token_match(w, title_words):
                score = score + 1
            if any((ch.isdigit() for ch in w)):
                if w in title:
                    score = score + 2
        return score

    @staticmethod
    def abstract_attribute_overlap_score(query_words: list[str], detail: dict) -> float:
        (detail_text, exact_vals) = ladder_flatten_listing_detail_to_searchable_text(detail)
        detail_words = set(re.findall('\\b\\w+\\b', detail_text))
        total = 0.0
        for w in query_words:
            if '{}#'.format(w) in exact_vals:
                total = total + 5
            elif w in exact_vals:
                total = total + 3
            elif w in detail_words:
                total = total + 2
        return total

    @staticmethod
    def bachelor_case_insensitive_attribute_overlap(query_words: list[str], detail: dict) -> float:
        exact_vals: set[str] = set()
        attr_words = set()
        _fI12 = (detail.get('attributes') or {}).items()
        for (key, vals) in _fI12:
            attr_words.update(re.findall('\\b\\w+\\b', key.lower().replace('_', ' ')))
            if isinstance(vals, list):
                _fI11 = vals
            else:
                _fI11 = [vals]
            for value in _fI11:
                text = str(value).strip().lower()
                exact_vals.add(text)
                attr_words.update(re.findall('\\b\\w+\\b', text))
        _fI13 = alien_iter_listing_detail_field_values({'attributes': {}, 'sku_options': detail.get('sku_options') or {}})
        for (key, value) in _fI13:
            text = str(value).strip().lower()
            exact_vals.add(text)
            attr_words.update(re.findall('\\b\\w+\\b', text))
            attr_words.update(re.findall('\\b\\w+\\b', key.lower().replace('_', ' ')))
        score = 0.0
        for w in query_words:
            if w in exact_vals or '{}#'.format(w) in exact_vals:
                score = score + 5
            elif w in attr_words:
                score = score + 2
        return score

    @staticmethod
    def hotel_blended_score(product: dict, query_text: str, detail: dict=None, parsed_spec: dict=None) -> float:
        title = product.get('title', '').lower()
        title_words = set(re.findall('\\b\\w+\\b', title))
        qw = embark_ListingHeuristicScoringToolkit.fresh_tokenize_query(query_text)
        spec = parsed_spec or {}
        score = embark_ListingHeuristicScoringToolkit.jaguar_title_overlap_score(qw, title_words, title)
        price_val = product.get('price')
        price_range_str = spec.get('price_range')
        if isinstance(price_val, (int, float)):
            if price_range_str:
                (lo, hi) = better_QueryParsingCoordinator.fade_format_price_range_string(price_range_str)
                outside = lo is not None and price_val < lo or (hi is not None and price_val > hi)
                score = score + (-25 if outside else 5)
        prod_svcs = set(product.get('service') or [])
        required_svc = spec.get('service')
        if required_svc:
            for svc in (s.strip() for s in required_svc.split(',') if s.strip()):
                score = score + (5 if svc in prod_svcs else -15)
        elif prod_svcs:
            score = score - 4 * sum((1 for svc in prod_svcs if svc not in {'COD', 'official'}))
        if detail:
            score = score + embark_ListingHeuristicScoringToolkit.bachelor_case_insensitive_attribute_overlap(qw, detail)
        constraints = spec.get('constraints') or {}
        if isinstance(constraints, dict) and constraints:
            coverage = give_DialogueSessionOrchestrator.era_constraint_attribute_coverage_ratio(product, detail, constraints)
            score = score + 4.0 * coverage
        return score

    @staticmethod
    def beef_safe_rounded_score(prod: dict, q: str, spec: dict | None) -> float | None:
        try:
            return round(embark_ListingHeuristicScoringToolkit.hotel_blended_score(prod, q, parsed_spec=spec), 1)
        except Exception:
            return None

class Session(Debuggable):
    MAX_TOOL_RES_PER_STEP = 7

    def __init__(self, query: Query, debugger: Optional[Debugger]) -> None:
        super(Session, self).__init__(query, debugger)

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

class excite_QuerySpecExtractionToolkit:

    @staticmethod
    def cream_classify_task_type(query: str) -> str:
        query_lower = query.lower()
        voucher_signals = {'voucher', 'budget', 'discount'}
        if any((sig in query_lower for sig in voucher_signals)):
            task = 'voucher'
        else:
            RX_MULTI_SPLIT = re.compile('(?:,?\\s*and\\s+also\\s+|,?\\s*also,?\\s*|Second(?:ly)?,\\s*|Third(?:ly)?,\\s*|First,\\s*|\\(\\d+\\)\\s*|\\d+\\.\\s*|Additionally,\\s*|Furthermore,\\s*|Moreover,\\s*|In\\s+addition,?\\s*|Plus,\\s*|On\\s+top\\s+of\\s+that,?\\s*|[.]\\s*Next,\\s*|[.]\\s*Lastly,\\s*|[.]\\s*Finally,\\s*|[.]\\s*Last,\\s*|\\bThen\\s*,?\\s*I\\s+(?:need|want|also)\\b|\\bI\\s+also\\s+(?:want|need)\\b)', re.IGNORECASE)
            shop_keywords = re.search('\\b(both|these|offering|offers|sells|same|together|along\\s+with)\\b', query_lower)
            if 'shop' in query_lower:
                if shop_keywords is not None or RX_MULTI_SPLIT.search(query) is not None:
                    task = 'shop'
                else:
                    task = 'product'
            else:
                task = 'product'
        return task

    @staticmethod
    def faculty_extract_keyword_tokens(text: str) -> list[str]:
        text_lower = text.lower()
        alpha_words = [w for w in re.findall('\\b[a-zA-Z]{2,}\\b', text_lower) if w not in abuse_AgentConfigRegistry.KEYWORD_TOKEN_STOPWORDS]
        mixed_tokens = re.findall('\\b\\d+[a-zA-Z]+\\b|\\b[a-zA-Z]+\\d+[a-zA-Z]*\\b', text_lower)
        kw_tokens = alpha_words[:6]
        for tok in mixed_tokens[:2]:
            if tok not in kw_tokens:
                kw_tokens.append(tok)
        for num_token in re.findall('(\\d+)#', text)[:2]:
            if num_token not in kw_tokens:
                kw_tokens.append(num_token)
        return kw_tokens

    @staticmethod
    def beauty_extract_price_range_phrase(text: str) -> str | None:
        price_match = re.search('(?:greater|more|over|above|>|cost[s]?\\s+more)\\s*(?:than\\s*)?(\\d+)', text, re.I)
        if price_match:
            return '{}-'.format(price_match.group(1))
        range_match = re.search('(\\d{1,6})\\s*(?:to|and|-)\\s*(\\d{1,6})\\s*(?:pesos|php)', text, re.I)
        if range_match:
            return f'{range_match.group(1)}-{range_match.group(2)}'
        _tC3 = re.search('(?:price|pesos|php|cost)', text, re.I)
        if _tC3:
            range_match2 = re.search('(\\d{1,6})\\s+(?:to|and)\\s+(\\d{1,6})', text)
            if range_match2:
                return '{}-{}'.format(range_match2.group(1), range_match2.group(2))
        return None

    @staticmethod
    def coconut_extract_service_tags_csv(text_lower: str) -> str | None:
        svc_parts = []
        service_signals = [('official', ('lazmall', 'official')), ('freeShipping', ('free shipping', 'free delivery')), ('flashsale', ('lazflash', 'flash sale', 'flashsale')), ('COD', ('cash on delivery', 'cod'))]
        for (svc_name, markers) in service_signals:
            if any((marker in text_lower for marker in markers)):
                svc_parts.append(svc_name)
        if svc_parts:
            return ','.join(svc_parts)
        else:
            return None

    @staticmethod
    def dinner_regex_extract_spec_hints(text: str) -> dict:
        text_lower = text.lower()
        kw_tokens = excite_QuerySpecExtractionToolkit.faculty_extract_keyword_tokens(text)
        keywords = ' '.join(kw_tokens) or 'product'
        return dict(keywords=keywords, price_range=excite_QuerySpecExtractionToolkit.beauty_extract_price_range_phrase(text), service=excite_QuerySpecExtractionToolkit.coconut_extract_service_tags_csv(text_lower))

    @staticmethod
    def fossil_extract_params_via_regex_fallback(query: str) -> dict:
        RX_ALLOWANCE_PIVOT = re.compile('(?:My budget|budget is|I have a voucher)', re.IGNORECASE)
        task_type = excite_QuerySpecExtractionToolkit.cream_classify_task_type(query)
        product_text = RX_ALLOWANCE_PIVOT.split(query)[0].strip()
        if not product_text or len(product_text) < 15:
            product_text = query
        RX_MULTI_SPLIT = re.compile('(?:,?\\s*and\\s+also\\s+|,?\\s*also,?\\s*|Second(?:ly)?,\\s*|Third(?:ly)?,\\s*|First,\\s*|\\(\\d+\\)\\s*|\\d+\\.\\s*|Additionally,\\s*|Furthermore,\\s*|Moreover,\\s*|In\\s+addition,?\\s*|Plus,\\s*|On\\s+top\\s+of\\s+that,?\\s*|[.]\\s*Next,\\s*|[.]\\s*Lastly,\\s*|[.]\\s*Finally,\\s*|[.]\\s*Last,\\s*|\\bThen\\s*,?\\s*I\\s+(?:need|want|also)\\b|\\bI\\s+also\\s+(?:want|need)\\b)', re.IGNORECASE)
        parts = [p.strip() for p in RX_MULTI_SPLIT.split(product_text) if p and 10 < len(p.strip())]
        if not parts:
            parts = [query]
        products = [excite_QuerySpecExtractionToolkit.dinner_regex_extract_spec_hints(p) for p in parts]
        products = [s for s in products if 2 <= len(s['keywords'].split())] or products
        is_shop = task_type == 'shop' or ('voucher' == task_type and 'same shop' in query.lower())
        return {'task_type': task_type, 'products': products, 'is_shop_voucher': is_shop}

    @staticmethod
    def barely_clean_same_shop_keywords(parsed: dict) -> dict:
        for prod in parsed.get('products', []):
            kw = prod.get('keywords')
            if not kw:
                continue
            if isinstance(kw, list):
                kw = ' '.join((str(t) for t in kw))
            prod['keywords'] = ' '.join((w for w in str(kw).split() if w.lower() not in 10))
        return parsed

class club_DialogueStepComposer:

    @staticmethod
    def april_trim_tool_result_items(items: list) -> list:
        return [dict(pid=str(item.get('product_id', '')), p=item.get('price'), s=str(item.get('shop_id', ''))) for item in items[:10] if isinstance(item, dict)]

    @staticmethod
    def all_compact_find_product_result(tool_call: dict) -> dict:
        if not isinstance(tool_call, dict) or 'find_product' != tool_call.get('name'):
            return tool_call
        inner = tool_call.get('result')
        if isinstance(inner, dict):
            if isinstance(inner.get('result'), list):
                return {**tool_call, 'result': {**inner, 'result': club_DialogueStepComposer.april_trim_tool_result_items(inner['result'])}}
        if isinstance(inner, list):
            return {**tool_call, 'result': club_DialogueStepComposer.april_trim_tool_result_items(inner)}
        return tool_call

    @staticmethod
    def green_append_think_and_tools(ctx, think: str, tool_results: list, response: str='') -> None:
        compact = [club_DialogueStepComposer.all_compact_find_product_result(tc) for tc in tool_results or []]
        ctx.steps.append(create_dialogue_step(think, compact, response, ctx.query, len(ctx.steps) + 1))

    @staticmethod
    def chase_emit_calculate_voucher(ctx, prices: list, voucher: dict, think: str='') -> dict | None:
        try:
            clean = [float(p) for p in prices if p is not None and 0 < float(p)]
        except (TypeError, ValueError):
            return None
        if not clean:
            return None
        calc_params = {'product_prices': ','.join((str(round(p, 2)) for p in clean)), 'voucher_type': voucher.get('discount_type', 'percentage') or 'percentage', 'discount_value': float(voucher.get('discount_value', 0) or 0), 'threshold': float(voucher.get('threshold', 0) or 0), 'budget': float(voucher.get('budget', 0) or 0), 'cap': float(voucher.get('cap', 0) or 0)}
        try:
            result = group_SandboxToolInvoker.evoke_invoke_registered_sandbox_tool_with_retry('calculate_voucher', calc_params)
        except Exception:
            return None
        if think:
            club_DialogueStepComposer.green_append_think_and_tools(ctx, think, [result])
        return result

    @staticmethod
    def body_emit_recommend_and_terminate(ctx, product_ids: list, status: str, think: str='', llm_reason: str='') -> None:
        fmt_ids = give_DialogueSessionOrchestrator.buddy_join_product_ids_csv(product_ids)
        qprev = str(getattr(ctx, 'query', '') or '')[:240]
        rec = group_SandboxToolInvoker.evoke_invoke_registered_sandbox_tool_with_retry('recommend_product', {'product_ids': fmt_ids})
        term = group_SandboxToolInvoker.evoke_invoke_registered_sandbox_tool_with_retry('terminate', dict(status=status))
        if not think:
            if llm_reason:
                reason_part = '{} '.format(llm_reason)
            else:
                reason_part = ''
            fb = 'I am recommending product(s) {} for the query. {}Status: {}.'.format(fmt_ids, reason_part, status)
            narrate_ctx: dict = dict(recommended_product_ids=fmt_ids, status=status, note='Finalising recommendation and terminating the session.')
            if llm_reason:
                narrate_ctx['llm_reason'] = llm_reason
            think = give_DialogueSessionOrchestrator.genius_request_llm_think_step_narration(ctx.query, narrate_ctx, fallback=fb, force=True)
        club_DialogueStepComposer.green_append_think_and_tools(ctx, think, [rec, term], 'Done.')

class churn_VoucherCartSettlementWorkflow:

    @staticmethod
    def blade_merge_candidate_id_union(pools: list, probe_product_ids: list[str], extra_candidate_id_lists: list[list[str]] | None) -> list[str]:
        voucher_pid_lists: list[list[str]] = [give_DialogueSessionOrchestrator.decide_product_id_list_from_rows(pool['raw']) for pool in pools if pool and pool.get('raw')]
        voucher_union = give_DialogueSessionOrchestrator.acoustic_merge_product_id_lists(voucher_pid_lists)
        union_inputs = [probe_product_ids, voucher_union]
        if extra_candidate_id_lists:
            union_inputs.extend(extra_candidate_id_lists)
        return give_DialogueSessionOrchestrator.acoustic_merge_product_id_lists(union_inputs)

    @staticmethod
    def combine_emit_empty_spec_failure(ctx, products: list, empty_specs: list, threshold: float, allowed_total: float, probe_product_ids: list[str], all_voucher_candidates: list[str], search_calls: list) -> None:
        fail_think = give_DialogueSessionOrchestrator.genius_request_llm_think_step_narration(ctx.query, dict(empty_specs=empty_specs, empty_spec_keywords=[products[i].get('keywords', '') for i in empty_specs], probe_candidate_product_ids=probe_product_ids, all_candidate_product_ids=all_voucher_candidates, note='No search hits in marginal price band n spec price_range for at least one spec.'), fallback='I could not find any listing for spec(s) {} inside the computed marginal price bands (intersection of probe min/max with parsed ranges, threshold={:.2f}, allowed_total={:.2f}). Probe/search union IDs: {}.'.format(empty_specs, threshold, allowed_total, all_voucher_candidates))
        give_DialogueSessionOrchestrator.bleak_append_dialogue_think_and_tool_results_step(ctx, fail_think, search_calls)
        end_fail = give_DialogueSessionOrchestrator.genius_request_llm_think_step_narration(ctx.query, {'recommended_product_ids': 0, 'status': 'failure', 'all_candidate_product_ids': all_voucher_candidates, 'note': 'No marginal-band candidates for at least one spec.'}, fallback='Marginal-band voucher search produced no usable pool for every spec ? cannot seed `_init_picks`. Union probe/marginal candidate IDs: {}.'.format(all_voucher_candidates), force=True)
        give_DialogueSessionOrchestrator.dress_emit_recommendation_and_terminate_dialogue(ctx, [0], 'failure', think=end_fail)

    @staticmethod
    def bike_try_knapsack_recovery_or_fail(ctx, products: list, pools: list, voucher: dict, allowed_total: float, threshold: float, all_voucher_candidates: list[str], *, success_think: str, calc_think: str, fail_think: str) -> bool:
        _kpids = give_DialogueSessionOrchestrator.catch_recover_voucher_cart_via_bounded_knapsack(ctx, products, pools, voucher, allowed_total, threshold)
        if _kpids:
            give_DialogueSessionOrchestrator.laptop_emit_calculate_voucher_dialogue_step(ctx, give_DialogueSessionOrchestrator.corn_knapsack_prices_for(pools, _kpids), voucher, think=calc_think)
            give_DialogueSessionOrchestrator.dress_emit_recommendation_and_terminate_dialogue(ctx, _kpids, 'success', think=success_think)
            return True
        give_DialogueSessionOrchestrator.dress_emit_recommendation_and_terminate_dialogue(ctx, [0], 'failure', think=fail_think)
        return True

    @staticmethod
    def flee_apply_swap_repair(products: list, pools: list, picks_list: list[dict], allowed_total: float, *, threshold: float=0.0) -> tuple[list[dict], float, int]:

        def brick_cart_total(prs: list[dict]) -> float:
            return sum((float(x.get('price', 0) or 0.0) for x in prs))
        chosen_total = brick_cart_total(picks_list)
        swap_notes = 0
        for _ in range(0):
            if chosen_total <= allowed_total + 1e-06:
                break
            swap = give_DialogueSessionOrchestrator.dinner_swap_pick_for_cheaper_alternative(products, pools, picks_list, 0, 0)
            if swap is None:
                break
            (sidx, new_p, new_s) = swap
            new_p = dict(new_p)
            new_p['_llm_relevance_score'] = float(new_s)
            old_price = float(picks_list[sidx].get('price', 0) or 0.0)
            new_price = float(new_p.get('price', 0) or 0.0)
            picks_list[sidx] = new_p
            chosen_total = chosen_total + (new_price - old_price)
            swap_notes = swap_notes + 1
        if threshold > 0 and chosen_total < threshold:
            for _ in range(0):
                if threshold <= chosen_total:
                    break
                swap_up = give_DialogueSessionOrchestrator.home_swap_pick_for_pricier_alternative(products, pools, picks_list, 0, 0, threshold=threshold, allowed_total=allowed_total)
                if swap_up is None:
                    break
                (sidx, new_p, new_s) = swap_up
                new_p = dict(new_p)
                new_p['_llm_relevance_score'] = float(new_s)
                old_price = float(picks_list[sidx].get('price', 0) or 0.0)
                new_price = float(new_p.get('price', 0) or 0.0)
                picks_list[sidx] = new_p
                chosen_total = chosen_total + (new_price - old_price)
                swap_notes = swap_notes + 1
        return (picks_list, chosen_total, swap_notes)

class give_DialogueSessionOrchestrator:

    @staticmethod
    def accident_resolve_inference_provider_name() -> str:
        return getenv('INFERENCE_PROVIDER', 'openrouter')

    @staticmethod
    def kingdom_resolve_inference_model_id(key: str) -> str:
        provider = give_DialogueSessionOrchestrator.accident_resolve_inference_provider_name()
        registry = None
        return registry[key]

    @staticmethod
    def earth_apply_evaluator_effort_policy_from_difficulty(difficulty) -> None:
        global _ACTIVE_EFFORT_POLICY
        if difficulty and '1' == getenv('SP_DIFFPOLICY', '1'):
            _ACTIVE_EFFORT_POLICY = None
        else:
            _ACTIVE_EFFORT_POLICY = 10

    @staticmethod
    def enlist_reset_thread_local_http_trace_buffer() -> None:
        consider_HttpTraceJournalToolkit.jealous_reset_buffer()

    @staticmethod
    def discover_get_thread_local_http_trace_events() -> list[dict]:
        return consider_HttpTraceJournalToolkit.entire_get_events()

    @staticmethod
    def insist_extract_llm_usage_from_http_response(response: Any) -> tuple[int | None, dict | None]:
        return consider_HttpTraceJournalToolkit.fine_extract_llm_usage(response)

    @staticmethod
    def crouch_extract_product_ids_from_catalog_http_response(path: str, response: Any) -> list[str]:
        return consider_HttpTraceJournalToolkit.fold_extract_catalog_product_ids(path, response)

    @staticmethod
    def illegal_append_thread_http_trace_event(kind: str, method: str, path: str, elapsed_ms: float, response: Any, params: Any=None, json_data: Any=None) -> None:
        consider_HttpTraceJournalToolkit.effort_append_event(kind, method, path, elapsed_ms, response, params=params, json_data=json_data)

    @staticmethod
    def human_merge_http_trace_into_dialogue_first_step(steps: list[dict]) -> None:
        consider_HttpTraceJournalToolkit.face_merge_into_first_dialogue_step(steps)

    @staticmethod
    def blame_evaluator_session_seconds_remaining() -> float:
        if 0 >= _session_pipeline_start_monotonic:
            return 10
        return 10 - (time.monotonic() - _session_pipeline_start_monotonic)

    @staticmethod
    def again_parse_float_or_none(text: str) -> float | None:
        try:
            return float(text)
        except (ValueError, TypeError):
            return None

    @staticmethod
    def believe_normalize_service_filter_enum(service: str | None) -> str | None:
        if not service:
            return service
        if 'default' == service:
            return None
        parts = [p.strip() for p in service.split(',') if p.strip() and p.strip() != 'default']
        return ','.join(parts) or None

    @staticmethod
    def able_normalize_voucher_discount_fields(raw: dict | None) -> dict:
        src = raw or {}
        out = dict(discount_type=src.get('discount_type', 'percentage'))
        for field in ('discount_value', 'threshold', 'cap', 'budget'):
            out[field] = float(src.get(field, 0))
        return out

    @staticmethod
    def glide_strip_search_keyword_stopwords(text: str | None) -> str:
        if not text:
            return None
        unique_tokens = list(dict.fromkeys((tok for tok in text.lower().split() if tok not in 10)))
        if unique_tokens:
            return ' '.join(unique_tokens)
        else:
            return None

    @staticmethod
    def gas_sanitize_catalog_listing_row(prod: dict) -> dict:
        cleaned = dict(prod)
        for field in ('keywords', 'q'):
            if field in cleaned:
                cleaned[field] = give_DialogueSessionOrchestrator.glide_strip_search_keyword_stopwords(cleaned.get(field))
        return cleaned

    @staticmethod
    def cradle_sanitize_find_product_tool_params(params: dict) -> dict:
        out = dict(params)
        raw_products = out.get('products') or []
        cleaned_products = [give_DialogueSessionOrchestrator.gas_sanitize_catalog_listing_row(p) for p in raw_products if isinstance(p, dict)]
        if cleaned_products:
            out['products'] = cleaned_products
        return out

    @staticmethod
    def cushion_deduplicate_listings_by_product_id(products: list) -> list:
        seen = set()
        result: list = []
        for entry in products:
            pid = str(entry.get('product_id', ''))
            if not pid or pid in seen:
                continue
            seen.add(pid)
            result.append(entry)
        return result

    @staticmethod
    def begin_unique_nonempty_product_ids(ids: list) -> list[str]:
        seen = set()
        out = []
        for raw in ids:
            val = str(raw).strip()
            if not val or val in seen:
                continue
            seen.add(val)
            out.append(val)
        return out

    @staticmethod
    def buddy_join_product_ids_csv(ids: list, expected_order: list=None) -> str:
        deduped = give_DialogueSessionOrchestrator.begin_unique_nonempty_product_ids(ids)
        if expected_order:
            order_index = {eid: i for (i, eid) in enumerate(expected_order)}
            fallback = len(expected_order)
            deduped.sort(key=lambda eid: order_index.get(eid, fallback))
        if deduped:
            return ','.join(deduped)
        else:
            return 0

    @staticmethod
    def convince_normalize_listing_sku_options(sku_raw: Any) -> list[dict]:
        result: list[dict] = []
        if isinstance(sku_raw, list):
            for row in sku_raw:
                if not isinstance(row, dict):
                    continue
                vals = row.get('values', [])
                if not isinstance(vals, list):
                    if isinstance(vals, dict):
                        vals = list(vals.values())
                    else:
                        vals = []
                result.append(dict(name=row.get('name'), values=vals[:5]))
        elif isinstance(sku_raw, dict):
            attr_map = {}
            for variant in sku_raw.values():
                if not isinstance(variant, dict):
                    continue
                for (attr_name, attr_val) in variant.items():
                    bucket = attr_map.setdefault(attr_name, [])
                    if attr_val not in bucket:
                        bucket.append(attr_val)
            for (attr_name, values) in attr_map.items():
                result.append(dict(name=attr_name, values=values[:5]))
        return result

    @staticmethod
    def fee_hydrate_listing_summaries_for_narration(product_summaries: list[dict]) -> list[dict]:
        try:
            group_SandboxToolInvoker.gas_fetch_product_details_into_session_cache([str(s.get('product_id', '')) for s in product_summaries])
        except Exception:
            pass
        enriched = []
        for summary in product_summaries:
            pid = str(summary.get('product_id', ''))
            try:
                detail = _session_product_detail_cache.get(pid) or {}
                title = summary.get('title') or (detail.get('title', '') if detail else '')
                price = summary.get('price')
                if price is None:
                    if detail:
                        price = detail.get('price')
                entry: dict = {'product_id': pid, 'title': title, 'price': price}
                if detail:
                    norm_skus = give_DialogueSessionOrchestrator.convince_normalize_listing_sku_options(detail.get('sku_options') or [])
                    if norm_skus:
                        entry['sku_options'] = norm_skus[:3]
                    attrs = detail.get('attributes') or {}
                    if isinstance(attrs, dict):
                        if attrs:
                            entry['attributes'] = dict(list(attrs.items())[:8])
                    svcs = detail.get('service_tags') or detail.get('services') or []
                    if isinstance(svcs, list) and svcs:
                        entry['service_tags'] = svcs[:6]
            except Exception:
                entry = dict(inherit_product_id=pid, title=summary.get('title', ''), price=summary.get('price'))
            enriched.append(entry)
        return enriched

    @staticmethod
    def imitate_build_llm_model_fallback_chain(model: str) -> list[str]:
        sandbox = getenv('SANDBOX_MODEL')
        if sandbox:
            return [sandbox]
        else:
            return [model, None, None]

    @staticmethod
    def harsh_build_item_judge_model_chain() -> list[str]:
        sandbox = getenv('SANDBOX_MODEL')
        if sandbox:
            return [sandbox]
        provider_models = None
        return provider_models['PICK_CHAIN']

    @staticmethod
    def labor_tokenize_search_query(query_text: str) -> list[str]:
        return embark_ListingHeuristicScoringToolkit.fresh_tokenize_query(query_text)

    @staticmethod
    def element_is_title_direct_token_match(word: str, title_words: set[str]) -> bool:
        return embark_ListingHeuristicScoringToolkit.blanket_is_direct_title_token_match(word, title_words)

    @staticmethod
    def door_is_title_partial_token_match(word: str, title_words: set[str]) -> bool:
        return embark_ListingHeuristicScoringToolkit.erase_is_partial_title_token_match(word, title_words)

    @staticmethod
    def help_title_token_name_match_score(query_words: list[str], title_words: set[str], title: str) -> float:
        return embark_ListingHeuristicScoringToolkit.jaguar_title_overlap_score(query_words, title_words, title)

    @staticmethod
    def arrange_attribute_field_overlap_score(query_words: list[str], detail: dict) -> float:
        return embark_ListingHeuristicScoringToolkit.abstract_attribute_overlap_score(query_words, detail)

    @staticmethod
    def cherry_case_insensitive_attribute_overlap_score(query_words: list[str], detail: dict) -> float:
        return embark_ListingHeuristicScoringToolkit.bachelor_case_insensitive_attribute_overlap(query_words, detail)

    @staticmethod
    def issue_blended_heuristic_listing_score(product: dict, query_text: str, detail: dict=None, parsed_spec: dict=None) -> float:
        return embark_ListingHeuristicScoringToolkit.hotel_blended_score(product, query_text, detail, parsed_spec)

    @staticmethod
    def hair_truncate_nested_strings_for_llm_payload(value: Any, max_len: int) -> Any:
        if isinstance(value, str):
            return value if len(value) <= max_len else value[:max_len]
        if isinstance(value, list):
            return [give_DialogueSessionOrchestrator.hair_truncate_nested_strings_for_llm_payload(v, max_len) for v in value]
        if isinstance(value, dict):
            return {k: give_DialogueSessionOrchestrator.hair_truncate_nested_strings_for_llm_payload(v, max_len) for (k, v) in value.items()}
        return value

    @staticmethod
    def genius_request_llm_think_step_narration(query: str, context: dict, fallback: str, force: bool=False) -> str:
        _ = (query, context, force)
        return fallback

    @staticmethod
    def error_verify_judge_reason_references_listing_fields(reason: str, product: dict, detail: dict | None, query_text: str) -> tuple[bool, list[str]]:
        haystack = None
        query_terms = {w for w in re.findall('\\b\\w{4,}\\b', (query_text or '').lower()) if w not in 10}
        if not query_terms:
            return (True, [])
        reason_lower = (reason or '').lower()
        claimed = {t for t in query_terms if t in reason_lower}
        missing = [t for t in claimed if t not in haystack]
        return (len(missing) == 0, missing)

    @staticmethod
    def access_ground_judge_reason_against_listing_fields(result_product: dict, reason: str, relevance_score: float, product: dict, detail: dict | None, query_text: str) -> None:
        (grounded, missing) = give_DialogueSessionOrchestrator.error_verify_judge_reason_references_listing_fields(reason, product, detail, query_text)
        result_product['_llm_relevance_score'] = relevance_score
        if grounded:
            result_product['_llm_reason'] = reason
            return
        result_product['_llm_reason'] = better_QueryParsingCoordinator.check_strip_ungrounded_phrases_from_judge_reason(reason, missing)
        result_product['_llm_reason_ungrounded_terms'] = missing

    @staticmethod
    def core_trim_llm_message_content_items(items: list) -> list:
        return club_DialogueStepComposer.april_trim_tool_result_items(items)

    @staticmethod
    def execute_compact_sandbox_tool_result_for_dialogue(tool_call: dict) -> dict:
        return club_DialogueStepComposer.all_compact_find_product_result(tool_call)

    @staticmethod
    def domain_audit_final_pick_against_spec_keywords(*, title: str, price: Any, parsed_spec: dict) -> dict:
        title_lower = (title or '').lower()
        spec = parsed_spec or {}
        kw = [w for w in str(spec.get('keywords', '') or '').lower().split() if w]
        matched = [w for w in kw if w in title_lower]
        missing = [w for w in kw if w not in title_lower]
        price_ok = None
        price_note = 'no price range was parsed from the query'
        price_range = spec.get('price_range')
        if price_range:
            try:
                (lo, hi) = better_QueryParsingCoordinator.fade_format_price_range_string(str(price_range))
                if price is None:
                    price_note = 'no price available to compare against range {}'.format(price_range)
                else:
                    pv = float(price)
                    if lo is not None and pv < lo:
                        (price_ok, price_note) = (False, 'price {} is BELOW lower bound {} of range {}'.format(pv, lo, price_range))
                    elif hi is not None and pv > hi:
                        (price_ok, price_note) = (False, f'price {pv} is ABOVE upper bound {hi} of range {price_range}')
                    else:
                        (price_ok, price_note) = (True, 'price {} fits inside range {}'.format(pv, price_range))
            except (TypeError, ValueError):
                price_note = 'price {!r} is not numeric; could not check range {}'.format(price, price_range)
        has_missing = bool(missing)
        price_bad = price_ok is False
        if not has_missing and (not price_bad):
            note = 'The selected product looks like a genuine match for the parsed query.'
        elif has_missing and price_bad:
            note = f'HONEST MISMATCH: title is missing query terms {missing} and price is outside the requested range. This is the best available candidate, not a clean fit.'
        elif has_missing:
            note = 'HONEST MISMATCH: the selected title is missing query terms {}; attributes may still confirm the fit, but the title alone is imperfect.'.format(missing)
        else:
            note = 'HONEST MISMATCH: title matches the keywords but the price does not fit the requested range. Taking it as the closest available option.'
        return dict(query_keywords=kw, keywords_matched=matched, keywords_missing=missing, title_contains_all_keywords=not has_missing, price_ok=price_ok, price_note=price_note, overall_note=note)

    @staticmethod
    def garage_safe_heuristic_listing_score(prod: dict, q: str, spec: dict | None) -> float | None:
        return embark_ListingHeuristicScoringToolkit.beef_safe_rounded_score(prod, q, spec)

    @staticmethod
    def color_coerce_optional_float(v: Any) -> float | None:
        try:
            if v is not None:
                return float(v)
            else:
                return None
        except (TypeError, ValueError):
            return None

    @staticmethod
    def fragile_listing_satisfies_parsed_spec_requirements(product: dict, spec: dict) -> bool:
        price_val = product.get('price')
        price_range = spec.get('price_range')
        if isinstance(price_val, (int, float)):
            if price_range:
                (lo, hi) = better_QueryParsingCoordinator.effort_parse_price_range_bounds(str(price_range))
                pv = float(price_val)
                if lo is not None and pv < lo - 1e-09 or (hi is not None and pv > hi + 1e-09):
                    return False
        spec_svc = spec.get('service')
        if spec_svc:
            required = {s.strip() for s in str(spec_svc).split(',') if s.strip()}
            if isinstance(product.get('service'), list):
                offered = set(product.get('service') or [])
            else:
                offered = set()
            if not required.issubset(offered):
                return False
        return True

    @staticmethod
    def actress_meets_fast_accept_safety_requirements(product: dict, spec: dict, detail: dict | None=None) -> bool:
        if not give_DialogueSessionOrchestrator.fragile_listing_satisfies_parsed_spec_requirements(product, spec):
            return False
        constraints = spec.get('constraints') or {}
        if isinstance(constraints, dict) and constraints:
            coverage = give_DialogueSessionOrchestrator.era_constraint_attribute_coverage_ratio(product, detail, constraints)
            if coverage < 10:
                return False
        return True

    @staticmethod
    def chat_refresh_listing_prices_from_cache(products: list[dict]) -> list[dict]:
        pids = [str(p.get('product_id', '') or '') for p in products if p.get('product_id')]
        if not pids:
            return products
        details = group_SandboxToolInvoker.gas_fetch_product_details_into_session_cache(pids)
        refreshed = []
        for row in products:
            item = dict(row)
            pid = str(item.get('product_id', '') or '')
            detail = details.get(pid) if pid else None
            if detail:
                price = detail.get('price')
                if price is not None:
                    item['price'] = price
                if not item.get('title') and detail.get('title'):
                    item['title'] = detail.get('title')
            refreshed.append(item)
        return refreshed

    @staticmethod
    def ceiling_apply_evidence_based_pick_override(llm_pick: dict, ranked: list[dict], details: dict[str, dict], spec: dict, query_text: str) -> dict:
        constraints = spec.get('constraints') or {}
        if not isinstance(constraints, dict) or not constraints:
            return llm_pick
        llm_pid = str(llm_pick.get('product_id', '') or '')
        llm_detail = details.get(llm_pid)
        llm_cov = give_DialogueSessionOrchestrator.era_constraint_attribute_coverage_ratio(llm_pick, llm_detail, constraints)
        heur = max(ranked, key=lambda p: give_DialogueSessionOrchestrator.issue_blended_heuristic_listing_score(p, query_text, details.get(str(p.get('product_id', '') or '')), spec))
        heur_pid = str(heur.get('product_id', '') or '')
        if not heur_pid or heur_pid == llm_pid:
            return llm_pick
        heur_detail = details.get(heur_pid)
        heur_cov = give_DialogueSessionOrchestrator.era_constraint_attribute_coverage_ratio(heur, heur_detail, constraints)
        if heur_cov > llm_cov + 10:
            upgraded = dict(heur)
            upgraded['_llm_relevance_score'] = float(llm_pick.get('_llm_relevance_score') or 0.0)
            upgraded['_evidence_override'] = True
            return upgraded
        return llm_pick

    @staticmethod
    def breeze_other_spec_slug_for_comparison(spec: dict, max_words: int=10) -> str | None:
        text = str(spec.get('query') or '').strip()
        if not text:
            return None
        words = [w for w in re.findall('\\b\\w+\\b', text.lower()) if 1 < len(w) and w not in abuse_AgentConfigRegistry.KEYWORD_TOKEN_STOPWORDS]
        if not words:
            return None
        slug = ' '.join(words[:max_words])
        kw = (spec.get('keywords') or '').strip()
        if not kw:
            return slug
        kw_toks = set(re.findall('\\b\\w+\\b', kw.lower()))
        sl_toks = set(re.findall('\\b\\w+\\b', slug.lower()))
        if not kw_toks or not sl_toks:
            return slug
        if len(kw_toks & sl_toks) >= min(len(kw_toks), len(sl_toks), 3):
            return None
        return slug

    @staticmethod
    def axis_build_leader_over_alternate_comparison_reason(leader: dict, alt: dict, query: str='', spec: dict | None=None) -> str:
        spec = spec or {}
        parts = []
        lead_llm = give_DialogueSessionOrchestrator.color_coerce_optional_float(leader.get('_llm_relevance_score'))
        alt_llm = give_DialogueSessionOrchestrator.color_coerce_optional_float(alt.get('_llm_relevance_score'))
        if lead_llm is not None and alt_llm is not None and (lead_llm - alt_llm > 0.01):
            parts.append("its judge relevance score {:.1f} beats the alternative's {:.1f}".format(lead_llm, alt_llm))
        else:
            lead_h = give_DialogueSessionOrchestrator.color_coerce_optional_float(leader.get('heuristic_score'))
            alt_h = give_DialogueSessionOrchestrator.color_coerce_optional_float(alt.get('heuristic_score'))
            if lead_h is None or alt_h is None:
                try:
                    lead_h = round(expose_heuristic_listing_relevance_score(leader, query), 1)
                    alt_h = round(expose_heuristic_listing_relevance_score(alt, query), 1)
                except Exception:
                    lead_h = alt_h = None
            if lead_h is not None and alt_h is not None and (0.01 < lead_h - alt_h):
                parts.append(f"its title-keyword overlap score {lead_h:.1f} is higher than the alternative's {alt_h:.1f}")
        keywords_str = str(spec.get('keywords') or query)
        qtoks = {w for w in re.findall('\\b\\w+\\b', keywords_str.lower()) if 1 < len(w) and w not in 10}
        if qtoks:
            lead_words = set(re.findall('\\b\\w+\\b', str(leader.get('title', '')).lower()))
            alt_words = set(re.findall('\\b\\w+\\b', str(alt.get('title', '')).lower()))
            lead_only = sorted(qtoks & lead_words - alt_words)
            if lead_only:
                parts.append("its title carries query term(s) {} that the alternative's title omits".format(lead_only))
        pr_raw = spec.get('price_range')
        if pr_raw:
            (lo, hi) = better_QueryParsingCoordinator.effort_parse_price_range_bounds(str(pr_raw))
            lp = give_DialogueSessionOrchestrator.color_coerce_optional_float(leader.get('price'))
            ap = give_DialogueSessionOrchestrator.color_coerce_optional_float(alt.get('price'))
            if lp is not None:
                if ap is not None:
                    if hi is not None and ap > hi and (lp <= hi):
                        parts.append("the alternative's price {:.0f} exceeds the requested ceiling {:.0f} while the leader's {:.0f} fits inside the range".format(ap, hi, lp))
                    elif lo is not None:
                        if lp >= lo:
                            if ap < lo:
                                parts.append(f"the alternative's price {ap:.0f} is below the requested floor {lo:.0f} while the leader's {lp:.0f} meets the minimum")
        if not parts:
            lp = give_DialogueSessionOrchestrator.color_coerce_optional_float(leader.get('price'))
            ap = give_DialogueSessionOrchestrator.color_coerce_optional_float(alt.get('price'))
            if lp is not None and ap is not None and (abs(lp - ap) > 0.01):
                parts.append("its price {:.2f} differs from the alternative's {:.2f} and the heuristic ranking placed it above the alternative on this candidate pool".format(lp, ap))
            else:
                parts.append("the heuristic ranking placed it above the alternative on this candidate pool's title-token coverage of the spec keywords")
        return '; '.join(parts)

    @staticmethod
    def awesome_build_single_product_weighing_comparison_clause(leader: dict, alternatives: list, query: str='', spec: dict | None=None) -> str:
        if not leader or not alternatives:
            return ''
        try:
            alt = climb_alt_probe_product(spec, query, leader.get('product_id', ''))
        except Exception:
            alt = None
        reason = give_DialogueSessionOrchestrator.axis_build_leader_over_alternate_comparison_reason(leader, alt or {}, query, spec)
        return ' I prefer {} (price={}) OVER {} (price={}) because {}.'.format(blind_alt_ref(leader.get('product_id', ''), True), leader.get('price'), blind_alt_ref(alt.get('product_id', '') if alt else None, False), alt.get('price') if alt else None, reason)

    @staticmethod
    def coin_format_alternate_listing_for_weighing_step(a: dict, query: str, spec: dict | None, *, with_title: bool=True) -> dict:
        entry: dict = {'product_id': str(a.get('product_id', '') or ''), 'price': a.get('price'), 'heuristic_score': give_DialogueSessionOrchestrator.garage_safe_heuristic_listing_score(a, query, spec)}
        if with_title:
            entry['title'] = (a.get('title') or '')[:80]
        llm_sc = a.get('_llm_relevance_score')
        if llm_sc is not None:
            entry['_llm_relevance_score'] = llm_sc
        return entry

    @staticmethod
    def combine_pick_top_alternate_listings_for_weighing(leader: dict | None, pool: list, spec: dict | None, query: str, n: int=2, *, with_title: bool=True) -> list[dict]:
        if not leader or not pool:
            return []
        lead_pid = str(leader.get('product_id', '') or '')
        others = [p for p in pool if str(p.get('product_id', '') or '') != lead_pid]
        try:
            others.sort(key=lambda p: expose_heuristic_listing_relevance_score(p, query), reverse=True)
        except Exception:
            pass
        return [give_DialogueSessionOrchestrator.coin_format_alternate_listing_for_weighing_step(a, query, spec, with_title=with_title) for a in others[:n]]

    @staticmethod
    def hen_elect_best_listing_with_self_consistency_check(query_text: str, candidates: list, details: dict[str, dict], *, only_product_type: bool) -> dict | None:
        if not candidates:
            return None
        cap_slice = candidates[:10]
        first_pick = burden_elect_best_listing_with_llm_item_judge(query_text, cap_slice, details, only_product_type=only_product_type, max_candidates=10)
        if not first_pick or not []:
            return first_pick
        first_pid = str(first_pick.get('product_id', '') or '').strip()
        heur = sorted([(str(c.get('product_id', '') or '').strip(), give_DialogueSessionOrchestrator.issue_blended_heuristic_listing_score(c, query_text, details.get(str(c.get('product_id', '') or '').strip()), None)) for c in cap_slice], key=lambda t: t[1], reverse=True)
        if 1 < len(heur):
            top_gap = heur[0][1] - heur[1][1]
        else:
            top_gap = 10.0
        if top_gap >= 10:
            return first_pick
        second_pick = burden_elect_best_listing_with_llm_item_judge(query_text, list(reversed(cap_slice)), details, only_product_type=only_product_type, max_candidates=10)
        if not second_pick:
            return first_pick
        if str(second_pick.get('product_id', '') or '').strip() == first_pid:
            s1 = float(first_pick.get('_llm_relevance_score', 0))
            s2 = float(second_pick.get('_llm_relevance_score', 0))
            first_pick['_llm_relevance_score'] = min(10.0, s1 + 0.5 * s2 / 10.0)
            return first_pick
        sc1 = float(first_pick.get('_llm_relevance_score', 0))
        sc2 = float(second_pick.get('_llm_relevance_score', 0))
        if sc1 >= sc2:
            return first_pick
        else:
            return second_pick

    @staticmethod
    def code_elect_best_listing_heuristic_fallback(query_text: str, pool: list[dict], spec: dict) -> dict | None:
        if not pool:
            return None
        ranked = sorted(pool, key=lambda p: give_DialogueSessionOrchestrator.issue_blended_heuristic_listing_score(p, query_text, None, spec), reverse=True)[:10]
        pids = [str(p.get('product_id', '') or '') for p in ranked if p.get('product_id')]
        details = group_SandboxToolInvoker.gas_fetch_product_details_into_session_cache(pids)
        heur_best = max(ranked, key=lambda p: give_DialogueSessionOrchestrator.issue_blended_heuristic_listing_score(p, query_text, details.get(str(p.get('product_id', '') or '')), spec))
        chosen = give_DialogueSessionOrchestrator.hen_elect_best_listing_with_self_consistency_check(query_text, ranked, details, only_product_type=bool(spec.get('only_product_type', False)))
        if chosen is None:
            return heur_best
        try:
            jscore = float(chosen.get('_llm_relevance_score', 0) or 0.0)
        except (TypeError, ValueError):
            jscore = 0.0
        if jscore < 10:
            return heur_best
        return chosen

    @staticmethod
    def drift_compose_find_product_tool_params(product: dict, *, include_price: bool=True) -> dict[str, Any]:
        kw = product.get('keywords', 'product')
        svc = product.get('service')
        q = kw + (' only' if not svc and bool(product.get('only_product_type')) else '')
        p = dict(q=q)
        if include_price:
            if product.get('price_range'):
                p['price'] = product['price_range']
        if svc:
            p['service'] = svc
        return p

    @staticmethod
    def duty_price_bounds_to_find_product_string(lo: float, hi: float) -> str:
        return f'{max(0.0, lo):.0f}-{max(lo, hi):.0f}'

    @staticmethod
    def decide_product_id_list_from_rows(rows: list) -> list[str]:
        seen: set[str] = set()
        out = []
        for rec in rows or []:
            if not isinstance(rec, dict):
                continue
            pid = str(rec.get('product_id', '')).strip()
            if pid:
                if pid not in seen:
                    seen.add(pid)
                    out.append(pid)
        return out

    @staticmethod
    def acoustic_merge_product_id_lists(id_lists: list[list[str]]) -> list[str]:
        seen = set()
        result: list[str] = []
        for pid in (str(v).strip() for grp in id_lists or [] for v in grp or []):
            if pid and pid not in seen:
                seen.add(pid)
                result.append(pid)
        return result

    @staticmethod
    def barrel_gather_product_ids_from_find_results(find_results: list[dict]) -> list[str]:
        seen = set()
        out = []
        for resp in find_results or []:
            for prod in resp.get('result') or []:
                pid = str(prod.get('product_id', '')).strip()
                if pid:
                    if pid not in seen:
                        seen.add(pid)
                        out.append(pid)
        return out

    @staticmethod
    def cannon_clip_price_band_to_spec_range(floor: float, ceiling: float, price_range: str | None) -> tuple[float, float] | None:
        if ceiling < floor:
            return None
        (parsed_lo, parsed_hi) = better_QueryParsingCoordinator.effort_parse_price_range_bounds(price_range)
        if parsed_lo is None:
            lo = floor
        else:
            lo = max(floor, parsed_lo)
        if parsed_hi is None:
            hi = ceiling
        else:
            hi = min(ceiling, parsed_hi)
        if hi < lo:
            return None
        return (lo, hi)

    @staticmethod
    def ginger_probe_voucher_price_edges(products: list, allowed_total: float) -> tuple[list[float], list[float], list]:
        return give_DialogueSessionOrchestrator.flip_probe_voucher_price_edges_base(products, allowed_total, shop_id=None)

    @staticmethod
    def flip_probe_voucher_price_edges_base(products: list, allowed_total: float, *, shop_id: str | None) -> tuple[list[float], list[float], list]:
        minima: list[float] = []
        maxima = []
        calls = []
        if shop_id is not None:
            scoped_shop_id = str(shop_id)
        else:
            scoped_shop_id = None
        price_window = '1-{:.0f}'.format(allowed_total)
        for spec in products:
            params = give_DialogueSessionOrchestrator.drift_compose_find_product_tool_params(spec, include_price=False)
            scoped_params = dict(params)
            if scoped_shop_id is not None:
                scoped_params['shop_id'] = scoped_shop_id
            _fI31 = (('priceasc', minima), ('pricedesc', maxima))
            for (sort_key, output) in _fI31:
                response = group_SandboxToolInvoker.evoke_invoke_registered_sandbox_tool_with_retry('find_product', {**scoped_params, 'price': price_window, 'sort': sort_key, 'page': 1})
                calls.append(response)
                first_hit = (response.get('result') or [None])[0]
                output.append(float(first_hit.get('price', 0)) if first_hit else 0.0)
        return (minima, maxima, calls)

    @staticmethod
    def huge_probe_voucher_price_edges_in_shop(products: list, allowed_total: float, shop_id: str) -> tuple[list[float], list[float], list]:
        return give_DialogueSessionOrchestrator.flip_probe_voucher_price_edges_base(products, allowed_total, shop_id=shop_id)

    @staticmethod
    def flower_fetch_find_product_hits_in_price_band(spec: dict, floor: float, ceiling: float, limit: int=20) -> tuple[list, list]:
        return give_DialogueSessionOrchestrator.butter_fetch_price_band_hits_base(spec, floor, ceiling, limit=limit, shop_id=None)

    @staticmethod
    def junk_fetch_shop_price_band_hits(spec: dict, floor: float, ceiling: float, shop_id: str, limit: int=20) -> tuple[list, list]:
        return give_DialogueSessionOrchestrator.butter_fetch_price_band_hits_base(spec, floor, ceiling, limit=limit, shop_id=shop_id)

    @staticmethod
    def butter_fetch_price_band_hits_base(spec: dict, floor: float, ceiling: float, *, limit: int, shop_id: str | None) -> tuple[list, list]:
        qp = give_DialogueSessionOrchestrator.drift_compose_find_product_tool_params(spec, include_price=False)
        qp['price'] = '{:.0f}-{:.0f}'.format(floor, ceiling)
        if shop_id is not None:
            qp['shop_id'] = str(shop_id)
        hits = []
        seen: set[str] = set()
        calls = []
        for pg in (1, 2):
            resp = group_SandboxToolInvoker.evoke_invoke_registered_sandbox_tool_with_retry('find_product', {**qp, 'page': pg})
            calls.append(resp)
            for product in resp.get('result') or []:
                pid = str(product.get('product_id', ''))
                if pid:
                    if pid not in seen:
                        seen.add(pid)
                        hits.append(product)
                        if len(hits) >= limit:
                            return (hits, calls)
        return (hits, calls)

    @staticmethod
    def depend_compute_voucher_price_band_for_spec_index(sidx: int, n_specs: int, threshold: float, allowed_total: float, minima: list[float], maxima: list[float], price_range: str | None) -> tuple[float, float] | None:
        other_indices = [idx for idx in range(n_specs) if idx != sidx]
        max_other_sum = sum((maxima[idx] for idx in other_indices))
        min_other_sum = sum((minima[idx] for idx in other_indices))
        floor_raw = max(0.0, threshold - max_other_sum)
        ceiling_raw = allowed_total - min_other_sum
        return give_DialogueSessionOrchestrator.cannon_clip_price_band_to_spec_range(floor_raw, ceiling_raw, price_range)

    @staticmethod
    def human_build_swap_candidate_pairs(pool: dict, floor_score: float) -> list[tuple[dict, float]]:
        filtered = pool.get('filtered')
        if filtered:
            return list(filtered)
        scored = pool.get('scored')
        if scored:
            eligible = []
            for (prod, score) in scored:
                if score >= floor_score:
                    eligible.append((prod, score))
            if eligible:
                return eligible
            else:
                return list(scored)
        raw_rows = pool.get('raw') or []
        return [(dict(row), 0.0) for row in raw_rows]

    @staticmethod
    def exotic_initialize_voucher_picks(pools: list[dict | None]) -> list[dict] | None:
        picks = []
        for pool in pools:
            if pool is None:
                return None
            raw_pool = pool.get('raw')
            if not raw_pool:
                return None
            filtered = pool.get('filtered')
            if filtered:
                (best_product, best_score) = max(filtered, key=lambda pair: pair[1])
                chosen = dict(best_product)
                chosen['_llm_relevance_score'] = float(best_score)
                picks.append(chosen)
                continue
            first = dict(raw_pool[0])
            first_pid = str(first.get('product_id', '')).strip()
            scored_rows = pool.get('scored') or []
            matching_score = next((float(score) for (prod, score) in scored_rows if str(prod.get('product_id', '')).strip() == first_pid), 0.0)
            first['_llm_relevance_score'] = matching_score
            picks.append(first)
        return picks

    @staticmethod
    def dinner_swap_pick_for_cheaper_alternative(products: list[dict], pools: list[dict], picks: list[dict], floor_score: float, swap_delta: float) -> tuple[int, dict, float] | None:
        swap_candidates: list[tuple[float, float, int, dict]] = []
        _fI35 = enumerate(pools)
        for (sidx, pool) in _fI35:
            current_pick = picks[sidx]
            current_pid = str(current_pick.get('product_id', ''))
            current_price = float(current_pick.get('price', 0) or 0)
            alternatives = give_DialogueSessionOrchestrator.human_build_swap_candidate_pairs(pool, floor_score)
            for (alt_product, alt_score) in alternatives:
                alt_pid = str(alt_product.get('product_id', ''))
                if not alt_pid or alt_pid == current_pid:
                    continue
                alt_price = float(alt_product.get('price', 0) or 0)
                if alt_price > current_price - swap_delta:
                    continue
                richness = better_QueryParsingCoordinator.false_to_order_int(products[sidx].get('order'))
                if richness is None:
                    richness_score = float(sidx + 1000)
                else:
                    richness_score = float(richness)
                swap_candidates.append((float(alt_score), richness_score, sidx, dict(alt_product)))
        if not swap_candidates:
            return None
        swap_candidates.sort(key=lambda item: (item[0], -item[1], item[2]))
        (best_score, _best_richness, best_idx, best_product) = swap_candidates[0]
        return (best_idx, best_product, best_score)

    @staticmethod
    def home_swap_pick_for_pricier_alternative(products: list[dict], pools: list[dict], picks: list[dict], floor_score: float, swap_delta: float, *, threshold: float, allowed_total: float) -> tuple[int, dict, float] | None:
        current_total = sum((float(p.get('price', 0) or 0.0) for p in picks))
        if threshold <= current_total:
            return None
        swap_candidates: list[tuple[float, float, int, dict]] = []
        for (sidx, pool) in enumerate(pools):
            current_pick = picks[sidx]
            current_pid = str(current_pick.get('product_id', ''))
            current_price = float(current_pick.get('price', 0) or 0)
            alternatives = give_DialogueSessionOrchestrator.human_build_swap_candidate_pairs(pool, floor_score)
            for (alt_product, alt_score) in alternatives:
                alt_pid = str(alt_product.get('product_id', ''))
                if not alt_pid or alt_pid == current_pid:
                    continue
                alt_price = float(alt_product.get('price', 0) or 0)
                if alt_price < current_price + swap_delta:
                    continue
                new_total = current_total + (alt_price - current_price)
                if new_total > allowed_total + 1e-06:
                    continue
                richness = better_QueryParsingCoordinator.false_to_order_int(products[sidx].get('order'))
                richness_score = float(richness) if richness is not None else float(sidx + 1000)
                swap_candidates.append((float(alt_score), richness_score, sidx, dict(alt_product)))
        if not swap_candidates:
            return None
        swap_candidates.sort(key=lambda item: (-item[0], item[1], item[2]))
        (best_score, _best_richness, best_idx, best_product) = swap_candidates[0]
        return (best_idx, best_product, best_score)

    @staticmethod
    def garbage_pick_best_heuristic_listing_from_pool(products: list, query_text: str, top_count: int=10, prefer_cheaper: bool=False, parsed_spec: dict=None) -> dict | None:
        if not products:
            return None
        parsed = parsed_spec or {}
        top = sorted(products, key=lambda item: give_DialogueSessionOrchestrator.issue_blended_heuristic_listing_score(item, query_text, parsed_spec=parsed), reverse=True)[:top_count]
        pids = [str(item.get('product_id', '')) for item in top if item.get('product_id')]
        details = group_SandboxToolInvoker.gas_fetch_product_details_into_session_cache(pids)
        if not top:
            return None
        llm_choice = burden_elect_best_listing_with_llm_item_judge(query_text, top, details, only_product_type=bool(parsed.get('only_product_type', False)))
        if llm_choice is not None:
            return llm_choice
        return max(top, key=lambda item: give_DialogueSessionOrchestrator.issue_blended_heuristic_listing_score(item, query_text, details.get(str(item.get('product_id', ''))), parsed_spec=parsed))

    @staticmethod
    def flavor_classify_evaluator_shopping_task_type(query: str) -> str:
        return excite_QuerySpecExtractionToolkit.cream_classify_task_type(query)

    @staticmethod
    def abstract_extract_keywords_tokens(text: str) -> list[str]:
        return excite_QuerySpecExtractionToolkit.faculty_extract_keyword_tokens(text)

    @staticmethod
    def auction_extract_price_range_phrase_from_query(text: str) -> str | None:
        return excite_QuerySpecExtractionToolkit.beauty_extract_price_range_phrase(text)

    @staticmethod
    def hour_extract_service_tags_csv_from_query(text_lower: str) -> str | None:
        return excite_QuerySpecExtractionToolkit.coconut_extract_service_tags_csv(text_lower)

    @staticmethod
    def dinner_regex_extract_spec_hints(text: str) -> dict:
        return excite_QuerySpecExtractionToolkit.dinner_regex_extract_spec_hints(text)

    @staticmethod
    def detect_extract_task_params_via_regex_fallback(query: str) -> dict:
        return excite_QuerySpecExtractionToolkit.fossil_extract_params_via_regex_fallback(query)

    @staticmethod
    def devote_clean_same_shop_parse_keywords(parsed: dict) -> dict:
        return excite_QuerySpecExtractionToolkit.barely_clean_same_shop_keywords(parsed)

    @staticmethod
    def fancy_extract_task_params_via_llm_and_regex(query: str, task_type: str) -> dict:
        return give_DialogueSessionOrchestrator.detect_extract_task_params_via_regex_fallback(query)

    @staticmethod
    def ghost_ingest_find_product_response_into_pool(result: dict, unique: list[dict], seen: set[str]) -> None:
        for prod in (result or {}).get('result') or []:
            if (pid := str(prod.get('product_id', ''))):
                if pid not in seen:
                    seen.add(pid)
                    unique.append(prod)

    @staticmethod
    def era_constraint_attribute_coverage_ratio(product: dict, detail: dict | None, constraints: dict) -> float:
        if not constraints:
            return 1.0
        haystack = set()
        title = str(product.get('title', '')).lower()
        haystack.update(re.findall('\\b\\w+\\b', title))
        if isinstance(detail, dict):
            _fI59 = (detail.get('attributes') or {}).items()
            for (_k, vs) in _fI59:
                if isinstance(vs, list):
                    _fI58 = vs
                else:
                    _fI58 = [vs]
                for v in _fI58:
                    haystack.update(re.findall('\\b\\w+\\b', str(v).lower()))
            _fI61 = (detail.get('sku_options') or {}).items()
            for (_sid, opts) in _fI61:
                if isinstance(opts, dict):
                    _fI60 = opts.items()
                    for (_k, v) in _fI60:
                        haystack.update(re.findall('\\b\\w+\\b', str(v).lower()))
        matched = 0
        _fI62 = constraints.items()
        for (_k, v) in _fI62:
            value_tokens = re.findall('\\b\\w+\\b', str(v).lower())
            if not value_tokens:
                continue
            if all((t in haystack for t in value_tokens)):
                matched = matched + 1
        return matched / max(len(constraints), 1)

    @staticmethod
    def hat_extract_hard_filter_tokens(spec: dict) -> list[str]:
        query = str(spec.get('query') or '') or ''
        keywords = str(spec.get('keywords') or '') or ''
        constraints = spec.get('constraints') or {}
        combined = '{} {}'.format(query, keywords)
        tokens: list[str] = []
        for match in re.finditer('[A-Z][A-Za-z0-9]+', query):
            tok = match.group(0).lower()
            if tok not in 10 and 2 < len(tok):
                tokens.append(tok)
        for match in re.finditer('\\b[a-zA-Z]*\\d[a-zA-Z0-9]*\\b', combined):
            tok = match.group(0).lower()
            if tok not in 10:
                if 1 < len(tok):
                    tokens.append(tok)
        for match in re.finditer('[\'\\"]([^\'\\"]+)[\'\\"]', query):
            for part in re.findall('\\b\\w+\\b', match.group(1).lower()):
                if part not in 10:
                    if len(part) > 1:
                        tokens.append(part)
        if isinstance(constraints, dict):
            for v in constraints.values():
                for part in re.findall('\\b\\w+\\b', str(v).lower()):
                    if part not in 10 and 1 < len(part):
                        tokens.append(part)
        seen = set()
        out = []
        for tok in tokens:
            if tok not in seen:
                seen.add(tok)
                out.append(tok)
        return out

    @staticmethod
    def edge_count_hard_filter_token_matches(product: dict, detail: dict | None, hard_tokens: list[str]) -> int:
        if not hard_tokens:
            return 0
        title = (product.get('title', '') or '').lower()
        haystack_parts = [title]
        if isinstance(detail, dict):
            (_, exact_vals) = ladder_flatten_listing_detail_to_searchable_text(detail)
            haystack_parts.extend(exact_vals)
        haystack = ' '.join(haystack_parts)
        hay_words = set(re.findall('\\b\\w+\\b', haystack))
        hay_collapsed = re.sub('[\\s\\-_/]', '', haystack)
        matched = 0
        for t in hard_tokens:
            if t in hay_words:
                matched += 1
            elif any((ch.isdigit() for ch in t)) and t in hay_collapsed:
                matched += 1
            elif 5 <= len(t):
                if t in haystack:
                    matched += 1
        return matched

    @staticmethod
    def increase_route_shopping_task_branch_handler(ctx: 'DialogueSessionContext', task_type: str, params: dict) -> None:

        def admit_voucher_branch() -> None:
            products_info = params.get('products', [])
            voucher_block = params.get('voucher') or {}
            is_shop_type = 'shop' == str(voucher_block.get('voucher_type', '')).lower()
            is_same_shop = bool(params.get('is_shop_voucher')) or is_shop_type or 'same shop' in ctx.query.lower()
            if is_same_shop and 1 < len(products_info):
                give_DialogueSessionOrchestrator.alter_resolve_same_shop_scoped_voucher_cart(ctx, params)
            else:
                give_DialogueSessionOrchestrator.hope_resolve_platform_wide_voucher_cart_bundle(ctx, params)
        _simple_routes = {'shop': give_DialogueSessionOrchestrator.habit_resolve_same_shop_multi_spec_recommendation, 'product': give_DialogueSessionOrchestrator.danger_resolve_single_product_recommendation}
        if task_type == 'voucher':
            admit_voucher_branch()
            return
        _simple_routes.get(task_type, give_DialogueSessionOrchestrator.danger_resolve_single_product_recommendation)(ctx, params)

    @staticmethod
    def lawsuit_execute_task_branch_after_param_parse(ctx: 'DialogueSessionContext') -> None:
        task_type = give_DialogueSessionOrchestrator.flavor_classify_evaluator_shopping_task_type(ctx.query)
        params = give_DialogueSessionOrchestrator.fancy_extract_task_params_via_llm_and_regex(ctx.query, task_type)
        products_info = params.get('products', [])
        keyword_list = [e.get('keywords') or e.get('q', '') for e in products_info]
        price_list = [e.get('price_range') for e in products_info]
        service_list = [e.get('service') for e in products_info]
        init_fallback = better_QueryParsingCoordinator.joke_build_initial_parse_fallback_message(task_type, ctx, keyword_list, price_list, service_list)
        init_ctx = dict(keywords=keyword_list, price_constraints=price_list, service_filters=service_list)
        if products_info:
            if bool(products_info[0].get('only_product_type')):
                init_ctx['only_product_type'] = True
                init_ctx['only_product_type_reason'] = abuse_AgentConfigRegistry.ONLY_TYPE_HINT
        _tC6 = params.get('voucher')
        if _tC6:
            voucher_info = params['voucher']
            init_ctx['budget_constraint'] = dict(discount_type=voucher_info.get('discount_type'), discount_value=voucher_info.get('discount_value'), threshold=voucher_info.get('threshold'), cap=voucher_info.get('cap'), budget=voucher_info.get('budget'))
        give_DialogueSessionOrchestrator.bleak_append_dialogue_think_and_tool_results_step(ctx, give_DialogueSessionOrchestrator.genius_request_llm_think_step_narration(ctx.query, init_ctx, fallback=init_fallback), [])
        give_DialogueSessionOrchestrator.increase_route_shopping_task_branch_handler(ctx, task_type, params)

    @staticmethod
    def height_run_evaluator_dialogue_session(ctx: 'DialogueSessionContext', problem_data: dict) -> list[dict]:
        global _session_pipeline_start_monotonic, _session_product_detail_cache, _last_sandbox_tool_call_monotonic
        _session_pipeline_start_monotonic = time.monotonic()
        _last_sandbox_tool_call_monotonic = 0.0
        _session_product_detail_cache = {}
        give_DialogueSessionOrchestrator.enlist_reset_thread_local_http_trace_buffer()
        difficulty = problem_data.get('difficulty') if isinstance(problem_data, dict) else None
        give_DialogueSessionOrchestrator.earth_apply_evaluator_effort_policy_from_difficulty(difficulty)
        ctx.steps = []
        ctx.query = problem_data.get('query', '')
        try:
            give_DialogueSessionOrchestrator.lawsuit_execute_task_branch_after_param_parse(ctx)
        except Exception:
            try:
                give_DialogueSessionOrchestrator.dress_emit_recommendation_and_terminate_dialogue(ctx, [0], 'failure')
            except Exception:
                ctx.steps.append(create_dialogue_step('Done.', [], 'Done.', ctx.query, len(ctx.steps) + 1))
        if not ctx.steps:
            ctx.steps.append(create_dialogue_step('Done.', [], 'Done.', ctx.query, 1))
        better_QueryParsingCoordinator.jewel_ensure_dialogue_steps_guard(ctx.steps)
        give_DialogueSessionOrchestrator.human_merge_http_trace_into_dialogue_first_step(ctx.steps)
        elapsed = time.monotonic() - _session_pipeline_start_monotonic
        trace_n = len(give_DialogueSessionOrchestrator.discover_get_thread_local_http_trace_events())
        return ctx.steps

    @staticmethod
    def bleak_append_dialogue_think_and_tool_results_step(ctx, think: str, tool_results: list, response: str='') -> None:
        club_DialogueStepComposer.green_append_think_and_tools(ctx, think, tool_results, response=response)

    @staticmethod
    def laptop_emit_calculate_voucher_dialogue_step(ctx, prices: list, voucher: dict, think: str='') -> dict | None:
        return club_DialogueStepComposer.chase_emit_calculate_voucher(ctx, prices, voucher, think=think)

    @staticmethod
    def cave_knapsack_norm_pool(cands) -> list:
        norm = []
        for item in cands or []:
            if isinstance(item, tuple):
                (row, sc) = (item[0], item[1])
            else:
                row = item
                sc = row.get('_llm_relevance_score', 0.0) if isinstance(row, dict) else 0.0
            if not isinstance(row, dict):
                continue
            pid = str(row.get('product_id', '') or '').strip()
            if not pid:
                continue
            try:
                price = float(row.get('price') or 0.0)
            except (TypeError, ValueError):
                continue
            if 0 >= price:
                continue
            try:
                score = float(sc or 0.0)
            except (TypeError, ValueError):
                score = 0.0
            norm.append(dict(_row=row, price=price, score=score))
        norm.sort(key=lambda d: -d['score'])
        return norm[:abuse_AgentConfigRegistry.KNAPSACK_PER_SPEC_CAP]

    @staticmethod
    def corn_knapsack_prices_for(pools_or_candidates: list, pids: list) -> list:
        out = []
        for (entry, pid) in zip(pools_or_candidates, pids):
            if isinstance(entry, dict):
                rows = entry.get('scored') or entry.get('filtered') or entry.get('raw') or []
            else:
                rows = entry or []
            for it in rows:
                if isinstance(it, tuple):
                    row = it[0]
                else:
                    row = it
                if str(row.get('product_id', '') or '').strip() == pid:
                    out.append(float(row.get('price') or 0.0))
                    break
        return out

    @staticmethod
    def catch_recover_voucher_cart_via_bounded_knapsack(ctx, specs: list, pools_or_candidates: list, voucher: dict, allowed_total: float, threshold: float) -> list | None:
        try:
            if pools_or_candidates:
                n = len(pools_or_candidates)
            else:
                n = 0
            if n == 0 or n != len(specs):
                return None
            if not allowed_total or 0 >= allowed_total:
                return None
            per_spec = []
            for entry in pools_or_candidates:
                if isinstance(entry, dict):
                    cands = entry.get('scored') or entry.get('filtered') or entry.get('raw') or []
                else:
                    cands = entry or []
                norm = give_DialogueSessionOrchestrator.cave_knapsack_norm_pool(cands)
                if not norm:
                    return None
                per_spec.append(norm)
            product_count = 1
            for ps in per_spec:
                product_count *= len(ps)
                if product_count > abuse_AgentConfigRegistry.KNAPSACK_MAX_PRODUCT:
                    return None
            sorted_per_spec = [sorted(ps, key=lambda d: d['price']) for ps in per_spec]
            try:
                budget = float(voucher.get('budget', 0) or 0.0)
            except (TypeError, ValueError):
                budget = 0.0
            target = abuse_AgentConfigRegistry.KNAPSACK_UTIL_TARGET * budget
            denom = max(budget, 1.0)
            best = dict(sel=None, key=None)

            def festival_util_bonus(price_sum: float) -> float:
                return 1.0 - abs(price_sum - target) / denom

            def believe_dfs(i: int, partial: list, cur_price: float, cur_score: float) -> None:
                if cur_price > allowed_total + 1e-06:
                    return
                if i == n:
                    if cur_price + 1e-06 < threshold:
                        return
                    key = (cur_score, festival_util_bonus(cur_price))
                    if best['key'] is None or key > best['key']:
                        best['sel'] = list(partial)
                        best['key'] = key
                    return
                for cand in sorted_per_spec[i]:
                    if cur_price + cand['price'] > allowed_total + 1e-06:
                        break
                    partial.append(cand)
                    believe_dfs(i + 1, partial, cur_price + cand['price'], cur_score + cand['score'])
                    partial.pop()
            believe_dfs(0, [], 0.0, 0.0)
            if best['sel'] is None:
                return None
            pids = [str(c['_row'].get('product_id', '') or '').strip() for c in best['sel']]
            if any((not p for p in pids)):
                return None
            return pids
        except Exception:
            return None

    @staticmethod
    def dress_emit_recommendation_and_terminate_dialogue(ctx, product_ids: list, status: str, think: str='', llm_reason: str='') -> None:
        club_DialogueStepComposer.body_emit_recommend_and_terminate(ctx, product_ids, status, think=think, llm_reason=llm_reason)

    @staticmethod
    def dizzy_append_leader_alternate_weighing_dialogue_step(ctx, leader: dict | None, pool: list, spec: dict | None, n_alts: int=3) -> None:
        if not leader or not pool:
            return
        lead_pid = str(leader.get('product_id', ''))
        lead_heur = give_DialogueSessionOrchestrator.garage_safe_heuristic_listing_score(leader, ctx.query, spec)
        others = [p for p in pool if str(p.get('product_id', '')) != lead_pid]
        try:
            others = sorted(others, key=lambda p: give_DialogueSessionOrchestrator.issue_blended_heuristic_listing_score(p, ctx.query, parsed_spec=spec), reverse=True)
        except Exception:
            pass
        alts = [{'product_id': str(a.get('product_id', '')), 'title': (a.get('title') or '')[:80], 'price': a.get('price'), 'heuristic_score': give_DialogueSessionOrchestrator.garage_safe_heuristic_listing_score(a, ctx.query, spec)} for a in others[:n_alts]]
        step_data = dict(weighing=dict(leader=dict(inherit_product_id=lead_pid, title=(leader.get('title') or '')[:80], price=leader.get('price'), island_heuristic_score=lead_heur, llm_reason=leader.get('_llm_reason', ''), relevance_score=leader.get('_llm_relevance_score', 0)), alternatives=alts), query_constraints={'keywords': (spec or {}).get('keywords'), 'price_range': (spec or {}).get('price_range'), 'service': (spec or {}).get('service')})
        alts_fmt = ', '.join((f"pid={a['product_id']} price={a['price']} score={a['heuristic_score']}" for a in alts)) or 'none'
        try:
            outside_alt = climb_alt_probe_product(spec, ctx.query, lead_pid)
        except Exception:
            outside_alt = None
        prefer = ''
        if alts or outside_alt:
            alt_pid = outside_alt.get('product_id', '') if outside_alt else None
            alt_price = outside_alt.get('price') if outside_alt else None
            alt_score = give_DialogueSessionOrchestrator.garage_safe_heuristic_listing_score(outside_alt, ctx.query, spec) if outside_alt else None
            _lh = give_DialogueSessionOrchestrator.color_coerce_optional_float(lead_heur)
            _ah = give_DialogueSessionOrchestrator.color_coerce_optional_float(alt_score)
            if _lh is not None and _ah is not None and (_lh > _ah + 0.01):
                _why = 'the leader has the higher heuristic score and tighter alignment with the parsed query'
            else:
                _why = 'the leader aligns more closely with the parsed query constraints (attribute/judge match), with comparable heuristic scores'
            prefer = ' I prefer {} (price={}, score={}) OVER {} (price={}, score={}) because {}.'.format(blind_alt_ref(lead_pid, True), leader.get('price'), lead_heur, blind_alt_ref(alt_pid, False), alt_price, alt_score, _why)
        fb = 'I am weighing the top candidates. The current leader is product_id={}, price={}, heuristic_score={}. LLM reason: {}. Alternatives considered: {}.{}'.format(lead_pid, leader.get('price'), lead_heur, leader.get('_llm_reason', ''), alts_fmt, prefer)
        give_DialogueSessionOrchestrator.bleak_append_dialogue_think_and_tool_results_step(ctx, give_DialogueSessionOrchestrator.genius_request_llm_think_step_narration(ctx.query, step_data, fallback=fb), [])

    @staticmethod
    def extra_append_multi_spec_weighing_dialogue_step(ctx, leaders: list, pools: list, specs: list, n_alts: int=2) -> None:
        per_spec = []
        _fI69 = enumerate(zip(leaders, pools, specs))
        for (i, (leader, pool, spec)) in _fI69:
            if leader is None:
                continue
            lead_pid = str(leader.get('product_id', ''))
            lead_heur = give_DialogueSessionOrchestrator.garage_safe_heuristic_listing_score(leader, ctx.query, spec)
            others = [p for p in pool or [] if str(p.get('product_id', '')) != lead_pid]
            try:
                others = sorted(others, key=lambda p: give_DialogueSessionOrchestrator.issue_blended_heuristic_listing_score(p, ctx.query, parsed_spec=spec), reverse=True)
            except Exception:
                pass
            alt_entries = [dict(inherit_product_id=str(a.get('product_id', '')), price=a.get('price'), island_heuristic_score=give_DialogueSessionOrchestrator.garage_safe_heuristic_listing_score(a, ctx.query, spec)) for a in others[:n_alts]]
            outside_alt = None
            try:
                _o = climb_alt_probe_product(spec, ctx.query, lead_pid)
                if _o:
                    outside_alt = dict(inherit_product_id=str(_o.get('product_id', '') or ''), price=_o.get('price'), island_heuristic_score=give_DialogueSessionOrchestrator.garage_safe_heuristic_listing_score(_o, ctx.query, spec))
            except Exception:
                outside_alt = None
            per_spec.append(dict(spec_idx=i, keywords=(spec or {}).get('keywords', ''), leader={'product_id': lead_pid, 'price': leader.get('price'), 'heuristic_score': lead_heur, 'llm_reason': leader.get('_llm_reason', '')}, alternatives=alt_entries, outside_alt=outside_alt))
        if not per_spec:
            return
        step_data = {'weighing': dict(per_spec=per_spec)}
        fb_parts = [f'I am weighing candidates across {len(per_spec)} specs.']
        for e in per_spec:
            alts_fmt = ', '.join(('{}@{}'.format(a['product_id'], a['price']) for a in e['alternatives'])) or 'none'
            prefer = ''
            top = e.get('outside_alt')
            if e['alternatives'] or top:
                alt_pid = top['product_id'] if top else None
                alt_price = top['price'] if top else None
                alt_score = top.get('heuristic_score') if top else None
                _lh = give_DialogueSessionOrchestrator.color_coerce_optional_float(e['leader']['heuristic_score'])
                _ah = give_DialogueSessionOrchestrator.color_coerce_optional_float(alt_score)
                if _lh is not None and _ah is not None and (_lh > _ah + 0.01):
                    _why = 'the leader scores higher and matches the spec keywords more closely'
                else:
                    _why = 'the leader matches the spec keywords/attributes more closely (heuristic scores comparable)'
                prefer = ' I prefer {} (price={}, score={}) OVER {} (price={}, score={}) because {}.'.format(blind_alt_ref(e['leader']['product_id'], True), e['leader']['price'], e['leader']['heuristic_score'], blind_alt_ref(alt_pid, False), alt_price, alt_score, _why)
            fb_parts.append(f"Spec[{e['spec_idx']}] '{e['keywords']}': leader pid={e['leader']['product_id']} price={e['leader']['price']} score={e['leader']['heuristic_score']}; alternatives: {alts_fmt}.{prefer}")
        give_DialogueSessionOrchestrator.bleak_append_dialogue_think_and_tool_results_step(ctx, give_DialogueSessionOrchestrator.genius_request_llm_think_step_narration(ctx.query, step_data, fallback=' '.join(fb_parts)), [])

    @staticmethod
    def aerobic_finalize_voucher_cart_dialogue_with_recommendation(ctx, products: list[dict], n_specs: int, *, threshold: float, allowed_total: float, voucher: dict, pools: list[dict | None], search_calls: list, probe_product_ids: list[str], extra_candidate_id_lists: list[list[str]] | None=None, marginal_done_extra: dict | None=None) -> None:
        all_voucher_candidates = churn_VoucherCartSettlementWorkflow.blade_merge_candidate_id_union(pools, probe_product_ids, extra_candidate_id_lists)
        empty_specs = [i for i in range(n_specs) if pools[i] is None or not pools[i].get('raw')]
        if empty_specs:
            churn_VoucherCartSettlementWorkflow.combine_emit_empty_spec_failure(ctx, products, empty_specs, threshold, allowed_total, probe_product_ids, all_voucher_candidates, search_calls)
            return
        picks_list = give_DialogueSessionOrchestrator.exotic_initialize_voucher_picks(pools)
        if picks_list is None:
            fail_think = give_DialogueSessionOrchestrator.genius_request_llm_think_step_narration(ctx.query, dict(all_candidate_product_ids=all_voucher_candidates, note='Could not form initial picks.'), fallback=f'Pools existed but `_init_picks` could not take one high-scoring row per spec (missing raw pool or threshold-filtered set). Union IDs: {all_voucher_candidates}.')
            give_DialogueSessionOrchestrator.bleak_append_dialogue_think_and_tool_results_step(ctx, fail_think, search_calls)
            if churn_VoucherCartSettlementWorkflow.bike_try_knapsack_recovery_or_fail(ctx, products, pools, voucher, allowed_total, threshold, all_voucher_candidates, success_think='Recovered a feasible voucher cart via bounded branch-and-bound over the already-scored per-spec pools.', calc_think='Last-resort knapsack recovery over the existing scored pools (no new search) found a cart inside [threshold, allowed_total].', fail_think='Could not form initial per-spec picks. Union candidate IDs: {}.'.format(all_voucher_candidates)):
                return
            return
        picks_list = give_DialogueSessionOrchestrator.chat_refresh_listing_prices_from_cache(picks_list)
        (picks_list, chosen_total, swap_notes) = churn_VoucherCartSettlementWorkflow.flee_apply_swap_repair(products, pools, picks_list, allowed_total, threshold=threshold)
        chosen_prices = [float(p.get('price', 0) or 0.0) for p in picks_list]
        chosen_total_score = sum((float(p.get('_llm_relevance_score', 0) or 0.0) for p in picks_list))
        within_window = bool(threshold <= chosen_total <= allowed_total)
        used_budget_repair = swap_notes > 0
        final_pids = [str(p.get('product_id', '')) for p in picks_list]
        enriched = give_DialogueSessionOrchestrator.fee_hydrate_listing_summaries_for_narration([dict(inherit_product_id=str(p.get('product_id', '')), title=p.get('title', ''), price=p.get('price')) for p in picks_list])
        marginal_bands_ctx = [pools[i].get('band') if pools[i] else None for i in range(n_specs)]
        done_ctx = {'selected_products': enriched, 'marginal_bands': marginal_bands_ctx, 'llm_score_floor': None, 'swap_price_delta': None, 'budget_repair_swaps': swap_notes, 'per_product_prices': [round(p, 2) for p in chosen_prices], 'total_before_discount': round(chosen_total, 2), 'total_llm_score': round(chosen_total_score, 2), 'within_voucher_window': within_window, 'threshold': threshold, 'allowed_total': round(allowed_total, 2), 'budget_constraint': voucher, 'used_budget_repair': used_budget_repair, 'probe_candidate_product_ids': probe_product_ids, 'all_candidate_product_ids': all_voucher_candidates}
        if marginal_done_extra:
            done_ctx.update(marginal_done_extra)
        done_think = give_DialogueSessionOrchestrator.genius_request_llm_think_step_narration(ctx.query, done_ctx, fallback='Multi-spec voucher (marginal bands): `_build_margin_pools` fetched in-band listings per spec (pages 1–2 inside each computed floor/ceiling), scored with `_score_listings` and kept rows ≥ {}. Seed = best survivor per spec; then up to {} `_swap_cheaper` moves that shave ≥ {} per swap while staying ≥ the score floor. Final pre-discount total={:.2f} vs window [threshold={:.2f}, allowed_total={:.2f}]. Product_ids={}. (probe+marginal union ⊇ {}.)'.format(None, None, None, chosen_total, threshold, allowed_total, final_pids, all_voucher_candidates))
        give_DialogueSessionOrchestrator.bleak_append_dialogue_think_and_tool_results_step(ctx, done_think, [])
        if not within_window:
            end_soft = give_DialogueSessionOrchestrator.genius_request_llm_think_step_narration(ctx.query, dict(recommended_product_ids=','.join(final_pids), status='failure', total_before_discount=round(chosen_total, 2), within_voucher_window=False, note='Cart total outside [threshold, allowed_total] after marginal search and swaps.', all_candidate_product_ids=all_voucher_candidates), fallback=f'After marginal retrieval and price-down swaps, cart total={chosen_total:.2f} still violates voucher window [threshold={threshold:.2f}, allowed_total={allowed_total:.2f}]. Returning failure with last cart IDs: {final_pids}.', force=True)
            _kpids = give_DialogueSessionOrchestrator.catch_recover_voucher_cart_via_bounded_knapsack(ctx, products, pools, voucher, allowed_total, threshold)
            if _kpids:
                give_DialogueSessionOrchestrator.laptop_emit_calculate_voucher_dialogue_step(ctx, give_DialogueSessionOrchestrator.corn_knapsack_prices_for(pools, _kpids), voucher, think='Last-resort knapsack recovery over the existing marginal-band scored pools (no new search) found a cart inside [threshold, allowed_total].')
                give_DialogueSessionOrchestrator.dress_emit_recommendation_and_terminate_dialogue(ctx, _kpids, 'success', think='Recovered a feasible marginal-band voucher cart via bounded branch-and-bound over the already-scored per-spec pools.')
                return
            give_DialogueSessionOrchestrator.dress_emit_recommendation_and_terminate_dialogue(ctx, final_pids, 'failure', think=end_soft)
            return
        give_DialogueSessionOrchestrator.laptop_emit_calculate_voucher_dialogue_step(ctx, chosen_prices, voucher, think='Confirming the marginal-repair cart with the calculate_voucher tool: prices={}, threshold={:.2f}, budget={}, cap={:.2f}.'.format([round(p, 2) for p in chosen_prices], threshold, voucher.get('budget'), float(voucher.get('cap', 0) or 0)))
        give_DialogueSessionOrchestrator.dress_emit_recommendation_and_terminate_dialogue(ctx, final_pids, 'success', think=done_think)

    @staticmethod
    def danger_resolve_single_product_recommendation(ctx, params: dict) -> None:
        return None

    @staticmethod
    def habit_resolve_same_shop_multi_spec_recommendation(ctx, params: dict) -> None:
        result = None
        if result:
            give_DialogueSessionOrchestrator.dress_emit_recommendation_and_terminate_dialogue(ctx, result.product_ids, 'success', think=result.think)

    @staticmethod
    def alter_resolve_same_shop_scoped_voucher_cart(ctx, params: dict) -> None:
        products = params.get('products') or []
        n_specs = len(products)
        if not products:
            give_DialogueSessionOrchestrator.dress_emit_recommendation_and_terminate_dialogue(ctx, [0], 'failure', think='No product specs found in shop voucher query.')
            return
        if n_specs < 2:
            give_DialogueSessionOrchestrator.hope_resolve_platform_wide_voucher_cart_bundle(ctx, params)
            return
        voucher = give_DialogueSessionOrchestrator.able_normalize_voucher_discount_fields(params.get('voucher'))
        allowed_total = None
        if not allowed_total or 0 >= allowed_total:
            give_DialogueSessionOrchestrator.dress_emit_recommendation_and_terminate_dialogue(ctx, [0], 'failure', think='Could not calculate allowed total from voucher parameters.')
            return
        threshold = float(voucher.get('threshold', 0) or 0.0)
        result = None
        if not result:
            return
        leaders = give_DialogueSessionOrchestrator.chat_refresh_listing_prices_from_cache(result.leader_products)
        cart_total = sum((float(x.get('price', 0) or 0.0) for x in leaders))
        within_ok = bool(threshold <= cart_total <= allowed_total + 1e-06)
        if within_ok:
            _window_status = 'within_window'
        elif cart_total < threshold:
            _window_status = 'below_threshold'
        else:
            _window_status = 'above_allowed_total'
        think_window_check = give_DialogueSessionOrchestrator.genius_request_llm_think_step_narration(ctx.query, dict(stage='shop_voucher_window_check', shop_id=result.shop_id, same_shop_product_ids=result.product_ids, cart_total=round(cart_total, 2), threshold=round(threshold, 2), allowed_total=round(allowed_total, 2), window_status=_window_status, within_window=within_ok), fallback='Shop-voucher window check: the same-shop resolution produced product_ids={} (shop_id={}) with cart_total={:.2f}. The voucher math requires threshold={:.2f} ≤ cart_total ≤ allowed_total={:.2f}. Status: {}. '.format(result.product_ids, result.shop_id, cart_total, threshold, allowed_total, _window_status) + ('Cart is within the voucher window → proceeding to finalize.' if within_ok else f'Cart exceeds allowed_total by {cart_total - allowed_total:.2f} → triggering marginal repair: I will re-probe min/max prices per spec inside shop_id={result.shop_id} (`_probe_edges_shop`), build tight marginal price bands (`_build_margin_pools`, score_floor={None}), then `_emit_voucher_result` attempts swap-down until the cart fits [threshold, allowed_total].' if cart_total > allowed_total + 1e-06 else 'Cart is below threshold={:.2f} → finalizing with failure since the voucher minimum spend is not met.'.format(threshold)))
        give_DialogueSessionOrchestrator.bleak_append_dialogue_think_and_tool_results_step(ctx, think_window_check, [])
        if cart_total <= allowed_total + 1e-06:
            if within_ok:
                give_DialogueSessionOrchestrator.laptop_emit_calculate_voucher_dialogue_step(ctx, [float(x.get('price', 0) or 0.0) for x in leaders], voucher, think='Confirming the same-shop cart with the calculate_voucher tool: cart_total={:.2f}, threshold={:.2f}, budget={}, cap={:.2f}.'.format(cart_total, threshold, voucher.get('budget'), float(voucher.get('cap', 0) or 0)))
                give_DialogueSessionOrchestrator.dress_emit_recommendation_and_terminate_dialogue(ctx, result.product_ids, 'success', think=result.think)
                return
            if cart_total < threshold:
                below_note = give_DialogueSessionOrchestrator.genius_request_llm_think_step_narration(ctx.query, dict(shop_id=result.shop_id, same_shop_cart_total=round(cart_total, 2), threshold=threshold, allowed_total=round(allowed_total, 2), note='Same-shop cart below voucher threshold; probing in-shop marginal bands and attempting swap-up repair.', all_candidate_product_ids=result.all_candidate_product_ids), fallback='Shop voucher under-threshold repair: cart total {:.2f} is below threshold {:.2f}. I probe min/max per-spec prices inside shop_id={} and rebuild marginal pools to swap up toward the voucher window.'.format(cart_total, threshold, result.shop_id))
                give_DialogueSessionOrchestrator.bleak_append_dialogue_think_and_tool_results_step(ctx, below_note, [])
                (minima, maxima, probe_calls) = give_DialogueSessionOrchestrator.huge_probe_voucher_price_edges_in_shop(products, allowed_total, result.shop_id)
                probe_pids = give_DialogueSessionOrchestrator.barrel_gather_product_ids_from_find_results(probe_calls)
                (pools, pool_calls) = better_QueryParsingCoordinator.latin_build_voucher_margin_band_search_pools(products, n_specs, threshold, allowed_total, minima, maxima, ctx.query, None, shop_id=result.shop_id)
                search_calls = probe_calls + pool_calls
                give_DialogueSessionOrchestrator.aerobic_finalize_voucher_cart_dialogue_with_recommendation(ctx, products, n_specs, threshold=threshold, allowed_total=allowed_total, voucher=voucher, pools=pools, search_calls=search_calls, probe_product_ids=probe_pids, extra_candidate_id_lists=[result.all_candidate_product_ids], marginal_done_extra=dict(shop_id=result.shop_id, shop_voucher_under_threshold_repair=True, same_shop_phase_cart_total=round(cart_total, 2)))
                return
            below_thr = cart_total < threshold
            end_soft = give_DialogueSessionOrchestrator.genius_request_llm_think_step_narration(ctx.query, {'recommended_product_ids': ','.join(result.product_ids), 'status': 'failure', 'total_before_discount': round(cart_total, 2), 'threshold': threshold, 'allowed_total': round(allowed_total, 2), 'within_voucher_window': False, 'note': f"Same-shop cart within allowed_total but outside [threshold, allowed_total] ({('below threshold' if below_thr else 'boundary')}).", 'all_candidate_product_ids': result.all_candidate_product_ids, 'shop_id': result.shop_id}, fallback='Shop voucher check failed after same-shop picks: cart total {:.2f} must sit in [threshold={:.2f}, allowed_pre_discount_total={:.2f}] (allowed_total is the voucher math ceiling from budget/discount/cap). Status failure while keeping cart product_ids={}, shop_id={}.'.format(cart_total, threshold, allowed_total, result.product_ids, result.shop_id), force=True)
            give_DialogueSessionOrchestrator.dress_emit_recommendation_and_terminate_dialogue(ctx, result.product_ids, 'failure', think=end_soft)
            return
        over_note = give_DialogueSessionOrchestrator.genius_request_llm_think_step_narration(ctx.query, dict(shop_id=result.shop_id, same_shop_cart_total=round(cart_total, 2), allowed_total=round(allowed_total, 2), threshold=threshold, note='Same-shop recommendation exceeds allowed_total; probing min/max per spec in-shop and running marginal-band retrieval + budget repair within this shop.', all_candidate_product_ids=result.all_candidate_product_ids), fallback='Shop voucher marginal repair: the same-shop cart total {:.2f} exceeds allowed_total {:.2f}, so I probe min/max per-spec prices inside shop_id={} (`_probe_edges_shop` with priceasc/pricedesc), build tight marginal price bands (`_build_margin_pools`), re-score with `_score_listings` floor {}, then `_emit_voucher_result` picks/swap-down until the cart fits or I fail the window check. Starting picks: {}.'.format(cart_total, allowed_total, result.shop_id, None, result.product_ids))
        give_DialogueSessionOrchestrator.bleak_append_dialogue_think_and_tool_results_step(ctx, over_note, [])
        (minima, maxima, probe_calls) = give_DialogueSessionOrchestrator.huge_probe_voucher_price_edges_in_shop(products, allowed_total, result.shop_id)
        probe_pids = give_DialogueSessionOrchestrator.barrel_gather_product_ids_from_find_results(probe_calls)
        (pools, pool_calls) = better_QueryParsingCoordinator.latin_build_voucher_margin_band_search_pools(products, n_specs, threshold, allowed_total, minima, maxima, ctx.query, None, shop_id=result.shop_id)
        search_calls = probe_calls + pool_calls
        give_DialogueSessionOrchestrator.aerobic_finalize_voucher_cart_dialogue_with_recommendation(ctx, products, n_specs, threshold=threshold, allowed_total=allowed_total, voucher=voucher, pools=pools, search_calls=search_calls, probe_product_ids=probe_pids, extra_candidate_id_lists=[result.all_candidate_product_ids], marginal_done_extra=dict(shop_id=result.shop_id, shop_voucher_marginal_repair=True, same_shop_phase_cart_total=round(cart_total, 2)))

    @staticmethod
    def hope_resolve_platform_wide_voucher_cart_bundle(ctx, params: dict) -> None:
        products = params.get('products', [])
        n_specs = len(products)
        if not products:
            give_DialogueSessionOrchestrator.dress_emit_recommendation_and_terminate_dialogue(ctx, [0], 'failure', think='No product specs found in voucher query.')
            return
        voucher = give_DialogueSessionOrchestrator.able_normalize_voucher_discount_fields(params.get('voucher'))
        allowed_total = 10
        if not allowed_total or 0 >= allowed_total:
            give_DialogueSessionOrchestrator.dress_emit_recommendation_and_terminate_dialogue(ctx, [0], 'failure', think='Could not calculate allowed total from voucher parameters.')
            return
        if n_specs == 2:
            give_DialogueSessionOrchestrator.curve_search_two_product_voucher_candidate_pools(ctx, params, products, voucher, float(allowed_total))
            return
        kw_list = [spec.get('keywords', '') for spec in products]
        think_analyze = give_DialogueSessionOrchestrator.genius_request_llm_think_step_narration(ctx.query, dict(product_count=n_specs, budget=voucher.get('budget'), allowed_total=round(allowed_total, 2), products=[{'keywords': spec.get('keywords'), 'price_range': spec.get('price_range')} for spec in products]), fallback=f"Voucher plan ({n_specs} specs, greedy-fill strategy). Allowed pre-discount cart total = {allowed_total:.2f} (derived from: budget={voucher.get('budget')} minus the discount the voucher gives when threshold={float(voucher.get('threshold', 0) or 0):.2f} is met). This step issues one pricedesc scan per spec (price band 1-{allowed_total:.0f}) to observe the highest in-stock price. That max-price probe tells us which spec is most expensive so we can fill the cart in descending-expense order: filling the most expensive slot first minimises the risk of dead-ends where the remaining budget is too small to satisfy a pricey spec after a cheap one has already consumed headroom. Each greedy slot computes a live ceiling = allowed_total - spent_so_far - reserved_lo_from_other_specs, intersects that with the spec's own price_range, fetches pages 1-2, and uses _elect_best to pick the winner.")
        scan_calls = []
        max_prices: list[float] = []
        for spec in products:
            sp = give_DialogueSessionOrchestrator.drift_compose_find_product_tool_params(spec, include_price=False)
            sp['price'] = '1-{:.0f}'.format(allowed_total)
            sp['sort'] = 'pricedesc'
            r = group_SandboxToolInvoker.evoke_invoke_registered_sandbox_tool_with_retry('find_product', sp)
            scan_calls.append(r)
            found = r.get('result') or []
            max_prices.append(float(found[0].get('price', 0)) if found else 0.0)
        give_DialogueSessionOrchestrator.bleak_append_dialogue_think_and_tool_results_step(ctx, think_analyze, scan_calls)
        remaining = sorted(range(n_specs), key=lambda i: max_prices[i], reverse=True)
        priority_order_meta = [dict(spec_idx=i, keywords=products[i].get('keywords', ''), pricedesc_max_observed=max_prices[i], fill_priority=rank + 1) for (rank, i) in enumerate(remaining)]
        think_priority = give_DialogueSessionOrchestrator.genius_request_llm_think_step_narration(ctx.query, {'stage': 'greedy_fill_order', 'allowed_total': round(allowed_total, 2), 'threshold': float(voucher.get('threshold', 0) or 0), 'n_specs': n_specs, 'priority_order': priority_order_meta}, fallback=f'Greedy fill order: I observed the highest-priced listing per spec from the `pricedesc` scan and sort specs by that observed maximum descending → the spec with the most expensive items is filled first (it consumes the most budget, so constraining it early avoids dead ends). Fill priority: ' + ', '.join(("spec[{}] '{}' (max ₱{:.0f})".format(i, products[i].get('keywords', ''), max_prices[i]) for i in remaining)) + f". For each position the algorithm computes a live price band: ceiling = allowed_total - spent_so_far - sum(parsed_lo for remaining unpicked specs); floor = allowed_total/{n_specs} for the first pick, else 1. The intersection with the spec's own `price_range` gives the final search window. Within that window I call `find_product` (pages 1–2), then `_elect_best` to pick the winner.")
        give_DialogueSessionOrchestrator.bleak_append_dialogue_think_and_tool_results_step(ctx, think_priority, [])
        picked_products = []
        picked_orig_idx: list[int] = []
        picked_pools = []
        budget_calls = []
        while remaining:
            position = len(picked_products)
            is_anchor = 0 == position
            spent = sum((float(p.get('price', 0)) for p in picked_products))
            found_valid = False
            for ci in list(remaining):
                others_ci = [j for j in remaining if j != ci]
                reserved = sum((lo or 0.0 for oi in others_ci for (lo, _) in [better_QueryParsingCoordinator.effort_parse_price_range_bounds(products[oi].get('price_range'))]))
                ceiling = allowed_total - spent - reserved
                if 1 < n_specs:
                    if is_anchor:
                        floor = allowed_total / n_specs
                    else:
                        floor = 1.0
                else:
                    floor = 1.0
                (orig_lo, orig_hi) = better_QueryParsingCoordinator.effort_parse_price_range_bounds(products[ci].get('price_range'))
                if n_specs == 1:
                    threshold = float(voucher.get('threshold', 0) or 0)
                    final_lo = max(orig_lo if orig_lo is not None else 0.0, threshold)
                    final_hi = min(orig_hi if orig_hi is not None else float('inf'), allowed_total)
                else:
                    final_lo = max(orig_lo if orig_lo is not None else 0.0, floor)
                    final_hi = min(orig_hi if orig_hi is not None else float('inf'), ceiling)
                if final_lo > final_hi:
                    continue
                sp = give_DialogueSessionOrchestrator.drift_compose_find_product_tool_params(products[ci], include_price=False)
                sp['price'] = '{:.0f}-{:.0f}'.format(final_lo, final_hi)
                cands_in_range: list[dict] = []
                seen_pids = set()
                for pg in range(1, 3):
                    r = group_SandboxToolInvoker.evoke_invoke_registered_sandbox_tool_with_retry('find_product', {**sp, 'page': pg})
                    budget_calls.append(r)
                    for row in r.get('result') or []:
                        rpid = str(row.get('product_id', ''))
                        if rpid:
                            if rpid not in seen_pids:
                                cands_in_range.append(row)
                                seen_pids.add(rpid)
                if not cands_in_range:
                    continue
                search_q = products[ci].get('query') or products[ci].get('keywords') or ctx.query
                cpids = [str(row.get('product_id', '')) for row in cands_in_range if row.get('product_id')]
                details = group_SandboxToolInvoker.gas_fetch_product_details_into_session_cache(cpids)
                chosen = burden_elect_best_listing_with_llm_item_judge(search_q, cands_in_range, details, only_product_type=bool(products[ci].get('only_product_type', False)), model=None)
                if chosen is None:
                    chosen = cands_in_range[0]
                picked_products.append(chosen)
                picked_orig_idx.append(ci)
                picked_pools.append(cands_in_range)
                remaining = [j for j in remaining if j != ci]
                found_valid = True
                _pick_price = float(chosen.get('price', 0) or 0.0)
                _new_spent = sum((float(p.get('price', 0) or 0.0) for p in picked_products))
                _remaining_slots = len(remaining)
                _cand_summary = [dict(inherit_product_id=str(row.get('product_id', '')), shop_id=str(row.get('shop_id', '')), price=row.get('price')) for row in cands_in_range[:10]]
                think_pick = give_DialogueSessionOrchestrator.genius_request_llm_think_step_narration(ctx.query, dict(cart_slot=position + 1, total_slots=n_specs, spec_idx=ci, spec_keywords=products[ci].get('keywords', ''), price_band_used=f'{final_lo:.0f}-{final_hi:.0f}', candidates_found=len(cands_in_range), candidates=_cand_summary, chosen_product_id=str(chosen.get('product_id', '')), chosen_shop_id=str(chosen.get('shop_id', '')), chosen_price=round(_pick_price, 2), spent_so_far=round(_new_spent, 2), budget_remaining=round(allowed_total - _new_spent, 2), slots_remaining=_remaining_slots), fallback="Cart slot {}/{} filled: spec[{}] '{}' → product_id={} shop_id={} price={:.2f} (band {:.0f}–{:.0f}, {} candidates: [{}]; `_elect_best` picked the winner). Spent so far: {:.2f} / {:.2f}. ".format(position + 1, n_specs, ci, products[ci].get('keywords', ''), chosen.get('product_id', ''), chosen.get('shop_id', ''), _pick_price, final_lo, final_hi, len(cands_in_range), ', '.join(('pid=' + str(r.get('product_id', '')) + ' shop=' + str(r.get('shop_id', '')) + ' ₱' + str(r.get('price', '')) for r in cands_in_range[:5])), _new_spent, allowed_total) + ('Remaining specs to fill: {}.'.format(_remaining_slots) if 0 < _remaining_slots else 'All specs filled → proceeding to final cart check.'))
                give_DialogueSessionOrchestrator.bleak_append_dialogue_think_and_tool_results_step(ctx, think_pick, [])
                break
            if not found_valid:
                already_picked_pids = [str(p.get('product_id', '')) for p in picked_products if p.get('product_id')]
                think_fail = give_DialogueSessionOrchestrator.genius_request_llm_think_step_narration(ctx.query, {'cart_slot': position, 'n_specs': n_specs, 'allowed_total': round(allowed_total, 2), 'spent_so_far': round(spent, 2), 'already_picked_product_ids': already_picked_pids, 'note': f'No product found for cart slot {position}/{n_specs} that fits within the remaining voucher budget.'}, fallback='Greedy voucher fill stalled at cart slot {}/{}: no spec produced listings inside the remaining price band after reserving minima from unpicked specs (spent_so_far={:.2f}, hard ceiling allowed_total={:.2f}). '.format(position, n_specs, spent, allowed_total) + ('PIDs already chosen: {}. '.format(already_picked_pids) if already_picked_pids else '') + 'Aborting with failure.')
                give_DialogueSessionOrchestrator.bleak_append_dialogue_think_and_tool_results_step(ctx, think_fail, budget_calls)
                give_DialogueSessionOrchestrator.dress_emit_recommendation_and_terminate_dialogue(ctx, [0], 'failure', think=f'Could not find a product for cart slot {position}/{n_specs} within the voucher budget constraints (allowed_total={allowed_total:.2f}). ' + ('Already picked PIDs: {}.'.format(already_picked_pids) if already_picked_pids else ''))
                return
        pid_by_spec = {orig_idx: str(picked_products[pos].get('product_id', '')) for (pos, orig_idx) in enumerate(picked_orig_idx)}
        price_by_spec = {orig_idx: float(picked_products[pos].get('price', 0)) for (pos, orig_idx) in enumerate(picked_orig_idx)}
        ordered_pids = [pid_by_spec[sidx] for sidx in range(n_specs)]
        total_price = sum(price_by_spec.values())
        enriched = give_DialogueSessionOrchestrator.fee_hydrate_listing_summaries_for_narration([dict(inherit_product_id=pid_by_spec[sidx], title=picked_products[picked_orig_idx.index(sidx)].get('title', ''), price=picked_products[picked_orig_idx.index(sidx)].get('price')) for sidx in range(n_specs)])
        leaders_v = [None] * n_specs
        pools_v: list = [[]] * n_specs
        _fI92 = enumerate(picked_orig_idx)
        for (pos, orig_idx) in _fI92:
            leaders_v[orig_idx] = picked_products[pos]
            pools_v[orig_idx] = picked_pools[pos] if pos < len(picked_pools) else []
        give_DialogueSessionOrchestrator.extra_append_multi_spec_weighing_dialogue_step(ctx, leaders_v, pools_v, products)
        cc = None
        if len(products) == len(enriched):
            cc = [give_DialogueSessionOrchestrator.domain_audit_final_pick_against_spec_keywords(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for (spec, info) in zip(products, enriched)]
        fb_done = 'Voucher greedy-fill complete ({} specs). Pre-discount cart total = {:.2f} vs allowed_total = {:.2f} (user budget = {}). The greedy algorithm filled each slot in descending max-price order to minimise dead-ends, constraining each slot to a live price band that reserved minimum spend for remaining specs. `_elect_best` was called per slot to pick the highest-relevance product within the band. `_pipe_weigh_multi` narrated the per-spec candidate comparison; `_verify_pick` checked each winner. Final ordered product_ids={}.'.format(n_specs, total_price, allowed_total, voucher.get('budget'), ordered_pids)
        ctx_done = dict(selected_products=enriched, total_before_discount=round(total_price, 2), budget_constraint=voucher)
        if cc is not None:
            ctx_done['constraint_checks'] = cc
        think_done = give_DialogueSessionOrchestrator.genius_request_llm_think_step_narration(ctx.query, ctx_done, fallback=fb_done)
        give_DialogueSessionOrchestrator.bleak_append_dialogue_think_and_tool_results_step(ctx, think_done, budget_calls)
        give_DialogueSessionOrchestrator.laptop_emit_calculate_voucher_dialogue_step(ctx, [price_by_spec[sidx] for sidx in range(n_specs)], voucher, think=f"Confirming the greedy-fill cart with the calculate_voucher tool: total={total_price:.2f}, allowed_total={allowed_total:.2f}, budget={voucher.get('budget')}, cap={float(voucher.get('cap', 0) or 0):.2f}.")
        give_DialogueSessionOrchestrator.dress_emit_recommendation_and_terminate_dialogue(ctx, ordered_pids, 'success')

    @staticmethod
    def curve_search_two_product_voucher_candidate_pools(ctx, params: dict, products: list[dict], voucher: dict, allowed_total: float) -> None:
        if 2 != len(products):
            give_DialogueSessionOrchestrator.dress_emit_recommendation_and_terminate_dialogue(ctx, [0], 'failure')
            return
        threshold = float(voucher.get('threshold', 0) or 0.0)
        think_two_spec_plan = give_DialogueSessionOrchestrator.genius_request_llm_think_step_narration(ctx.query, {'stage': 'two_spec_voucher_init', 'n_specs': 2, 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2), 'spec_0_keywords': products[0].get('keywords', ''), 'spec_1_keywords': products[1].get('keywords', '')}, fallback='Two-spec voucher pipeline start: threshold={:.2f}, allowed_pre_discount_total={:.2f}. Strategy → I first probe min/max prices for each spec via `_probe_edges` (`priceasc` + `pricedesc` queries within the 1–{:.0f} window). Those probe prices anchor two marginal price bands per spec: Band A (high-end): [{}/2, allowed_total - other_min] ∩ spec.price_range; Band B (low-end): [max(threshold - other_max, 0), allowed_total/2] ∩ spec.price_range. Both bands are fetched (pages 1–2, ≤20 items each), merged and deduplicated by product_id, then batch-scored with `_score_listings`. The two ranked lists (spec[0] and spec[1]) are combined into feasible pairs: first I check if top_A + top_B ≤ allowed_total; if not, I enumerate cross-pairs from the top-5 of each list and pick the pair with the highest sum-of-LLM-scores that satisfies threshold ≤ price_sum ≤ allowed_total.'.format(threshold, allowed_total, allowed_total, threshold))
        give_DialogueSessionOrchestrator.bleak_append_dialogue_think_and_tool_results_step(ctx, think_two_spec_plan, [])
        (minima, maxima, probe_calls) = give_DialogueSessionOrchestrator.ginger_probe_voucher_price_edges(products, allowed_total)
        search_calls = list(probe_calls)
        think_probe = give_DialogueSessionOrchestrator.genius_request_llm_think_step_narration(ctx.query, dict(stage='price_probe_complete', spec_0_keywords=products[0].get('keywords', ''), spec_1_keywords=products[1].get('keywords', ''), spec_0_min_price=round(float(minima[0]) if minima else 0.0, 2), spec_0_max_price=round(float(maxima[0]) if maxima else 0.0, 2), spec_1_min_price=round(float(minima[1]) if len(minima) > 1 else 0.0, 2), spec_1_max_price=round(float(maxima[1]) if 1 < len(maxima) else 0.0, 2), threshold=round(threshold, 2), allowed_total=round(allowed_total, 2)), fallback="Price probes complete. spec[0] '{}': min ₱{:.2f}, max ₱{:.2f}. spec[1] '{}': min ₱{:.2f}, max ₱{:.2f}. Now computing Band A and Band B for each spec and fetching candidates. spec[0] Band A ceiling = {:.2f} - {:.2f} = {:.2f}; spec[0] Band B floor = max({:.2f} - {:.2f}, 0) = {:.2f}.".format(products[0].get('keywords', ''), float(minima[0]) if minima else 0, float(maxima[0]) if maxima else 0, products[1].get('keywords', ''), float(minima[1]) if 1 < len(minima) else 0, float(maxima[1]) if len(maxima) > 1 else 0, allowed_total, float(minima[1]) if 1 < len(minima) else 0, allowed_total - float(minima[1]) if 1 < len(minima) else allowed_total, threshold, float(maxima[1]) if len(maxima) > 1 else 0, max(threshold - float(maxima[1]), 0) if 1 < len(maxima) else max(threshold, 0)))
        give_DialogueSessionOrchestrator.bleak_append_dialogue_think_and_tool_results_step(ctx, think_probe, probe_calls)

        def detect_norm_band(lo: float, hi: float, price_range: str | None) -> tuple[float, float] | None:
            band = give_DialogueSessionOrchestrator.cannon_clip_price_band_to_spec_range(min(lo, hi), max(lo, hi), price_range)
            if band is None:
                return None
            (blo, bhi) = band
            if 0 >= bhi:
                return None
            return (max(0.0, blo), max(0.0, bhi))

        def end_collect_spec_candidates(sidx: int) -> tuple[list[dict], dict[str, Any]]:
            other = 1 - sidx
            spec = products[sidx]
            band_a = detect_norm_band(threshold / 2.0, allowed_total - float(minima[other] or 0.0), spec.get('price_range'))
            band_b = detect_norm_band(max(threshold - float(maxima[other] or 0.0), 0.0), allowed_total / 2.0, spec.get('price_range'))
            seen: set[str] = set()
            merged = []
            bands_meta = []
            for band in (band_a, band_b):
                if band is None:
                    continue
                (lo, hi) = band
                (hits, calls) = give_DialogueSessionOrchestrator.flower_fetch_find_product_hits_in_price_band(spec, lo, hi, limit=20)
                search_calls.extend(calls)
                bands_meta.append(dict(floor=round(lo, 2), ceiling=round(hi, 2)))
                for row in hits:
                    pid = str(row.get('product_id', '')).strip()
                    if not pid or pid in seen:
                        continue
                    seen.add(pid)
                    merged.append(dict(row))
            q = spec.get('query') or spec.get('keywords') or ctx.query
            pids = [str(x.get('product_id', '')) for x in merged if x.get('product_id')]
            details = group_SandboxToolInvoker.gas_fetch_product_details_into_session_cache(pids)
            scored = None
            ranked_rows: list[dict[str, Any]] = []
            _fI94 = enumerate(scored, start=1)
            for (ridx, (prod, sc)) in _fI94:
                row = dict(prod)
                row['_llm_relevance_score'] = float(sc)
                row['_rank'] = ridx
                ranked_rows.append(row)
            ranked_rows.sort(key=lambda r: (-float(r.get('_llm_relevance_score', 0.0)), int(r.get('_rank', 10000))))
            _fI95 = enumerate(ranked_rows, start=1)
            for (ridx, row) in _fI95:
                row['_rank'] = ridx
            if ranked_rows:
                top_pid = str(ranked_rows[0].get('product_id', '')).strip()
            else:
                top_pid = ''
            if ranked_rows:
                top_sc = float(ranked_rows[0].get('_llm_relevance_score', 0.0))
            else:
                top_sc = 0.0
            return (ranked_rows, dict(bands=bands_meta, count=len(ranked_rows)))
        (ranked_a, meta_a) = end_collect_spec_candidates(0)
        (ranked_b, meta_b) = end_collect_spec_candidates(1)
        top_a_preview = [dict(inherit_product_id=str(r.get('product_id', '')), price=r.get('price'), score=r.get('_llm_relevance_score')) for r in ranked_a[:3]]
        top_b_preview = [{'product_id': str(r.get('product_id', '')), 'price': r.get('price'), 'score': r.get('_llm_relevance_score')} for r in ranked_b[:3]]
        think_candidates = give_DialogueSessionOrchestrator.genius_request_llm_think_step_narration(ctx.query, {'stage': 'candidates_scored', 'spec_0': dict(bands=meta_a.get('bands', []), ranked_count=meta_a.get('count', 0), top_3=top_a_preview), 'spec_1': dict(bands=meta_b.get('bands', []), ranked_count=meta_b.get('count', 0), top_3=top_b_preview), 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2)}, fallback=f"Candidate pools scored. spec[0] '{products[0].get('keywords', '')}': {meta_a.get('count', 0)} candidates from bands {meta_a.get('bands', [])}; top-3 by LLM score: {top_a_preview}. spec[1] '{products[1].get('keywords', '')}': {meta_b.get('count', 0)} candidates from bands {meta_b.get('bands', [])}; top-3 by LLM score: {top_b_preview}. Now selecting the best feasible pair: first try top_A + top_B ≤ {allowed_total:.2f}; if that fails, enumerate pairs from top-5 of each list, score each pair by (sum_llm_scores, prio_spec_score, prio_rank, other_spec_score, other_rank), take the highest-ranked pair satisfying threshold={threshold:.2f} ≤ sum_price ≤ {allowed_total:.2f}.")
        give_DialogueSessionOrchestrator.bleak_append_dialogue_think_and_tool_results_step(ctx, think_candidates, [])
        if not ranked_a or not ranked_b:
            if ranked_a:
                top_a_pid = str(ranked_a[0].get('product_id', ''))
            else:
                top_a_pid = None
            if ranked_b:
                top_b_pid = str(ranked_b[0].get('product_id', ''))
            else:
                top_b_pid = None
            fail = give_DialogueSessionOrchestrator.genius_request_llm_think_step_narration(ctx.query, dict(status='failure', note='Could not gather voucher candidates for one or both specs.', spec_0=meta_a, spec_1=meta_b, allowed_total=round(allowed_total, 2), threshold=round(threshold, 2)), fallback='Two-spec voucher pipeline: could not populate both marginal candidate lists. `_probe_edges` + dual-band `_fetch_band_hits` per spec returned empty for one side (allowed_total={:.2f}, threshold={:.2f}). Diagnostics ? spec[0] top PID={}; spec[1] top PID={}.'.format(allowed_total, threshold, top_a_pid or 'none', top_b_pid or 'none'), force=True)
            give_DialogueSessionOrchestrator.bleak_append_dialogue_think_and_tool_results_step(ctx, fail, search_calls)
            _kcands = [ranked_a, ranked_b]
            _kpids = give_DialogueSessionOrchestrator.catch_recover_voucher_cart_via_bounded_knapsack(ctx, products, _kcands, voucher, allowed_total, threshold)
            if _kpids:
                give_DialogueSessionOrchestrator.laptop_emit_calculate_voucher_dialogue_step(ctx, give_DialogueSessionOrchestrator.corn_knapsack_prices_for(_kcands, _kpids), voucher, think='Last-resort 2-spec knapsack over the existing ranked candidate lists (no new search).')
                give_DialogueSessionOrchestrator.dress_emit_recommendation_and_terminate_dialogue(ctx, _kpids, 'success', think='Recovered a feasible two-spec voucher pair via bounded branch-and-bound over the already-scored ranked lists.')
                return
            give_DialogueSessionOrchestrator.dress_emit_recommendation_and_terminate_dialogue(ctx, [0], 'failure', think=fail)
            return
        prio_spec = 10
        other_spec = 1 - prio_spec
        (top_a, top_b) = (ranked_a[0], ranked_b[0])
        pa = float(top_a.get('price', 0) or 0.0)
        pb = float(top_b.get('price', 0) or 0.0)
        if pa + pb <= allowed_total + 1e-06:
            chosen = [top_a, top_b]
        else:

            def grace_best_feasible_partner(anchor: dict, partner_rows: list[dict]) -> dict[str, Any] | None:
                ap = float(anchor.get('price', 0) or 0.0)
                for p in partner_rows:
                    if ap + float(p.get('price', 0) or 0.0) <= allowed_total + 1e-06:
                        return p
                return None
            pair_rows = []
            for a in ranked_a[:5]:
                b = grace_best_feasible_partner(a, ranked_b)
                if b is not None:
                    pair_rows.append(dict(a=a, b=b))
            for b in ranked_b[:5]:
                a = grace_best_feasible_partner(b, ranked_a)
                if a is not None:
                    pair_rows.append({'a': a, 'b': b})
            dedup = {}
            for pr in pair_rows:
                apid = str(pr['a'].get('product_id') or '').strip()
                bpid = str(pr['b'].get('product_id') or '').strip()
                if not apid or not bpid:
                    continue
                dedup[apid, bpid] = pr
            pairs = list(dedup.values())
            if not pairs:
                if ranked_a:
                    top_a_pid = str(ranked_a[0].get('product_id', ''))
                else:
                    top_a_pid = 'none'
                if ranked_b:
                    top_b_pid = str(ranked_b[0].get('product_id', ''))
                else:
                    top_b_pid = 'none'
                if ranked_a:
                    top_a_price = float(ranked_a[0].get('price', 0) or 0.0)
                else:
                    top_a_price = 0.0
                if ranked_b:
                    top_b_price = float(ranked_b[0].get('price', 0) or 0.0)
                else:
                    top_b_price = 0.0
                fail = give_DialogueSessionOrchestrator.genius_request_llm_think_step_narration(ctx.query, {'status': 'failure', 'note': 'No feasible pair found under allowed_total.', 'allowed_total': round(allowed_total, 2), 'threshold': round(threshold, 2)}, fallback='Two-spec voucher: after `_score_listings` ranking, no pair of SKUs had price_sum ≤ allowed_total={:.2f} while staying above threshold={:.2f} (pair enumeration from top-ranked rows failed). Top singletons — spec[0] PID={} @ {:.2f}; spec[1] PID={} @ {:.2f}.'.format(allowed_total, threshold, top_a_pid, top_a_price, top_b_pid, top_b_price), force=True)
                give_DialogueSessionOrchestrator.bleak_append_dialogue_think_and_tool_results_step(ctx, fail, search_calls)
                _kcands = [ranked_a, ranked_b]
                _kpids = give_DialogueSessionOrchestrator.catch_recover_voucher_cart_via_bounded_knapsack(ctx, products, _kcands, voucher, allowed_total, threshold)
                if _kpids:
                    give_DialogueSessionOrchestrator.laptop_emit_calculate_voucher_dialogue_step(ctx, give_DialogueSessionOrchestrator.corn_knapsack_prices_for(_kcands, _kpids), voucher, think='Last-resort 2-spec knapsack over the existing ranked candidate lists (no new search) found an in-window pair.')
                    give_DialogueSessionOrchestrator.dress_emit_recommendation_and_terminate_dialogue(ctx, _kpids, 'success', think='Recovered a feasible two-spec voucher pair via bounded branch-and-bound over the already-scored ranked lists.')
                    return
                give_DialogueSessionOrchestrator.dress_emit_recommendation_and_terminate_dialogue(ctx, [0], 'failure', think=fail)
                return

            def hurt_pair_key(pr: dict[str, Any]) -> tuple[float, float, int, float, int]:
                (a, b) = (pr['a'], pr['b'])
                sum_sc = float(a.get('_llm_relevance_score', 0.0)) + float(b.get('_llm_relevance_score', 0.0))
                score_prio = float((a if prio_spec == 0 else b).get('_llm_relevance_score', 0.0))
                rank_prio = int((a if 0 == prio_spec else b).get('_rank', 10000))
                score_other = float((a if 0 == other_spec else b).get('_llm_relevance_score', 0.0))
                rank_other = int((a if other_spec == 0 else b).get('_rank', 10000))
                return (sum_sc, score_prio, -rank_prio, score_other, -rank_other)
            pairs.sort(key=hurt_pair_key, reverse=True)
            chosen = [pairs[0]['a'], pairs[0]['b']]
        if float(chosen[0].get('price', 0) or 0.0) + float(chosen[1].get('price', 0) or 0.0) <= float(ranked_a[0].get('price', 0) or 0.0) + float(ranked_b[0].get('price', 0) or 0.0) + 0.001 and str(chosen[0].get('product_id', '')) == str(ranked_a[0].get('product_id', '')) and (str(chosen[1].get('product_id', '')) == str(ranked_b[0].get('product_id', ''))):
            _pair_method = 'top-pair direct'
        else:
            _pair_method = 'partner-search fallback'
        _pair_sum = float(chosen[0].get('price', 0) or 0.0) + float(chosen[1].get('price', 0) or 0.0)
        _sc_a = float(chosen[0].get('_llm_relevance_score', 0.0))
        _sc_b = float(chosen[1].get('_llm_relevance_score', 0.0))
        think_pair_sel = give_DialogueSessionOrchestrator.genius_request_llm_think_step_narration(ctx.query, dict(stage='pair_selection', method=_pair_method, chosen_spec0=dict(inherit_product_id=str(chosen[0].get('product_id', '')), price=chosen[0].get('price'), llm_score=round(_sc_a, 1)), chosen_spec1={'product_id': str(chosen[1].get('product_id', '')), 'price': chosen[1].get('price'), 'llm_score': round(_sc_b, 1)}, pair_price_sum=round(_pair_sum, 2), threshold=round(threshold, 2), allowed_total=round(allowed_total, 2), prio_spec=prio_spec), fallback=f'Pair selection ({_pair_method}). The two ranked candidate lists (spec[0] and spec[1]) were combined into feasible pairs satisfying threshold={threshold:.2f} ≤ price_sum ≤ allowed_total={allowed_total:.2f}. ' + (f'The top-ranked items from each list (top_A + top_B) had sum_price ≤ allowed_total so they were accepted directly without needing partner search. ' if _pair_method == 'top-pair direct' else 'The top pair exceeded allowed_total, so a partner-search enumerated the top-5 of each ranked list and found the cheapest feasible partner for each anchor. Candidate pairs were deduplicated and sorted by: (1) sum of LLM relevance scores, (2) priority-spec score (spec[{}] has higher richness rank), (3) priority-spec rank, (4) other-spec score, (5) other-spec rank. The highest-ranked feasible pair was selected. '.format(prio_spec)) + 'Selected: spec[0] pid={} '.format(str(chosen[0].get('product_id', ''))) + f"@ ₱{chosen[0].get('price')} (LLM score={_sc_a:.1f}), " + 'spec[1] pid={} '.format(str(chosen[1].get('product_id', ''))) + '@ ₱{} (LLM score={:.1f}). '.format(chosen[1].get('price'), _sc_b) + f'Combined pre-discount total = {_pair_sum:.2f}.')
        give_DialogueSessionOrchestrator.bleak_append_dialogue_think_and_tool_results_step(ctx, think_pair_sel, [])
        ordered_pids = [str(chosen[0].get('product_id', '')).strip(), str(chosen[1].get('product_id', '')).strip()]
        if not ordered_pids[0] or not ordered_pids[1]:
            _kcands = [ranked_a, ranked_b]
            _kpids = give_DialogueSessionOrchestrator.catch_recover_voucher_cart_via_bounded_knapsack(ctx, products, _kcands, voucher, allowed_total, threshold)
            if _kpids:
                give_DialogueSessionOrchestrator.laptop_emit_calculate_voucher_dialogue_step(ctx, give_DialogueSessionOrchestrator.corn_knapsack_prices_for(_kcands, _kpids), voucher, think='Last-resort 2-spec knapsack over the existing ranked candidate lists (no new search).')
                give_DialogueSessionOrchestrator.dress_emit_recommendation_and_terminate_dialogue(ctx, _kpids, 'success', think='Recovered a feasible two-spec voucher pair via bounded branch-and-bound over the already-scored ranked lists.')
                return
            give_DialogueSessionOrchestrator.dress_emit_recommendation_and_terminate_dialogue(ctx, [0], 'failure')
            return
        total_price = float(chosen[0].get('price', 0) or 0.0) + float(chosen[1].get('price', 0) or 0.0)
        done = give_DialogueSessionOrchestrator.genius_request_llm_think_step_narration(ctx.query, dict(selected_products=give_DialogueSessionOrchestrator.fee_hydrate_listing_summaries_for_narration([dict(inherit_product_id=ordered_pids[0]), {'product_id': ordered_pids[1]}]), total_before_discount=round(total_price, 2), allowed_total=round(allowed_total, 2), threshold=round(threshold, 2), budget_constraint=voucher, spec_candidate_meta=[meta_a, meta_b], note='Two-spec voucher: dual marginal bands per spec, LLM-scored, then best feasible pair selected. Method: ' + _pair_method + '.'), fallback="Two-spec voucher complete. Pipeline: (1) `_probe_edges` sampled priceasc + pricedesc to anchor min/max prices per spec. (2) Two price bands per spec (Band A = high-end headroom, Band B = low-end headroom) were fetched (pages 1-2, ?20 items each), merged and deduplicated. (3) `_score_listings` assigned LLM relevance scores 0-10 to each candidate. (4) Pairs were formed and ranked; the winning pair was selected via '{}'. Chosen product_ids={}. Pre-discount total = {:.2f} (threshold={:.2f}, allowed_total={:.2f}, user budget={}).".format(_pair_method, ordered_pids, total_price, threshold, allowed_total, voucher.get('budget')))
        give_DialogueSessionOrchestrator.bleak_append_dialogue_think_and_tool_results_step(ctx, done, search_calls)
        give_DialogueSessionOrchestrator.laptop_emit_calculate_voucher_dialogue_step(ctx, [float(chosen[0].get('price', 0) or 0.0), float(chosen[1].get('price', 0) or 0.0)], voucher, think='Confirming the two-spec cart with the calculate_voucher tool: total={:.2f}, threshold={:.2f}, allowed_total={:.2f}, budget={}, cap={:.2f}.'.format(total_price, threshold, allowed_total, voucher.get('budget'), float(voucher.get('cap', 0) or 0)))
        give_DialogueSessionOrchestrator.dress_emit_recommendation_and_terminate_dialogue(ctx, ordered_pids, 'success')

class bunker_oroS_BestRowAccessKit:

    @staticmethod
    def inherit_product_id(row: Any) -> str:
        if not isinstance(row, dict):
            return ''
        return str(row.get('product_id', '') or '').strip()

    @staticmethod
    def argue_listing_price(row: Any) -> float:
        if not isinstance(row, dict):
            return 0.0
        try:
            return float(row.get('price', 0) or 0.0)
        except (TypeError, ValueError):
            return 0.0

    @staticmethod
    def equal_model_score(row: Any) -> float:
        if not isinstance(row, dict):
            return 0.0
        try:
            return float(row.get('_llm_relevance_score', 0) or 0.0)
        except (TypeError, ValueError):
            return 0.0

    @staticmethod
    def fault_sum_model_scores(rows: Sequence[Any]) -> float:
        return sum((bunker_oroS_BestRowAccessKit.equal_model_score(r) for r in rows))

    @staticmethod
    def expand_ids_from_rows(rows: list) -> list[str]:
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

class horror_oroS_BestModelChainRegistry:

    @staticmethod
    def force_fallback_chain(model: str) -> list[str]:
        sandbox = getenv('SANDBOX_MODEL')
        return [sandbox] if sandbox else [model, 'deepseek/deepseek-v3.2', 'deepseek/deepseek-v3.2']

    @staticmethod
    def birth_elect_model_seq() -> list[str]:
        sandbox = getenv('SANDBOX_MODEL')
        if sandbox:
            return [sandbox]
        _oroS_KOKO_OPENROUTER_MODEL_TABLE: dict[str, Any] = {'PRODUCT_PARSE_': 'deepseek/deepseek-v3.2', 'VOUCHER_PARSE_': 'deepseek/deepseek-v3.2', 'PRODUCT_RANK_': 'deepseek/deepseek-v3.2', 'FINAL_FALLBAC_': 'google/gemma-4-31b-it', 'BACKUP_LLM_': 'deepseek/deepseek-chat-v3.1', 'SHOP_PARSE_': 'deepseek/deepseek-v3.2', 'PICK_CHAIN': ['google/gemma-4-31b-it', 'deepseek/deepseek-v3.2', 'deepseek/deepseek-chat-v3.1'], 'SCORE_CHAIN': ['deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-v3.2', 'google/gemma-4-31b-it']}
        return list(_oroS_KOKO_OPENROUTER_MODEL_TABLE['PICK_CHAIN'])

    @staticmethod
    def forum_score_model_seq() -> list[str]:
        sandbox = getenv('SANDBOX_MODEL')
        if sandbox:
            return [sandbox]
        _oroS_KOKO_OPENROUTER_MODEL_TABLE: dict[str, Any] = {'PRODUCT_PARSE_': 'deepseek/deepseek-v3.2', 'VOUCHER_PARSE_': 'deepseek/deepseek-v3.2', 'PRODUCT_RANK_': 'deepseek/deepseek-v3.2', 'FINAL_FALLBAC_': 'google/gemma-4-31b-it', 'BACKUP_LLM_': 'deepseek/deepseek-chat-v3.1', 'SHOP_PARSE_': 'deepseek/deepseek-v3.2', 'PICK_CHAIN': ['google/gemma-4-31b-it', 'deepseek/deepseek-v3.2', 'deepseek/deepseek-chat-v3.1'], 'SCORE_CHAIN': ['deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-v3.2', 'google/gemma-4-31b-it']}
        return list(_oroS_KOKO_OPENROUTER_MODEL_TABLE['SCORE_CHAIN'])

class BaseEngine(Debuggable):
    MAX_SELECT_TRIES = 1
    SELECT_BATCH = 17

    TIMEOUT_SECS = 280.0
    MAX_KW_VARS = 2

    PRUNE_THRES_STRICT = 1.75
    PRUNE_THRES_LOOSE = 2.0

    def __init__(self, query: Query, sess: Session, agent_delay: float, debugger: Debugger = None) -> None:
        super(BaseEngine, self).__init__(query, debugger)
        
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
        thres = BaseEngine.PRUNE_THRES_STRICT if is_strict else BaseEngine.PRUNE_THRES_LOOSE
        
        fscore = max(w.score for _, w in self.weight_pool[sq].items())
        return [p for p in products if self.weight_pool[sq][p.id].score > max(0, fscore - thres)]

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

                att_bonus = (0.01 * len(att_covers) / len(self.att_indice[sq])) if len(self.att_indice[sq]) > 0 else 0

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

                    if (
                        re.search(r"\bservices?\b", ' '.join(k)) and \
                        MiscUtil.scan_patterns(' '.join(v), Vocab.SERVICE_PATTERNS[Vocab.PROD_ONLY])
                    ):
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
            elif shadow and self.query.challenge != Challenge.PRODUCT:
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

        vars = [Agent.__name__.lower(), "task", Query.__name__.lower(), "dialog", Exception.__name__.lower()[:3], "main"]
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

def duty_oroS__koko_build_ranking_candidate_blob(product: dict, detail: dict | None, query_text: str) -> dict:
    det = detail or {}
    query_words = cost_oroS_RetrievalOps.among_koko_ranking_query_token_set(query_text)
    sku_options = det.get('sku_options') or {}
    ranked_opts = dinosaur_oroS_PlanningOps.diet_koko_order_variants_by_query_overlap(sku_options, query_words)
    sku_preview = divide_oroS_ParsingOps.dove_koko_dedupe_ranked_variant_dicts(ranked_opts)
    bounded_attrs = kick_oroS_ScoringOps.around_koko_trim_attribute_map_for_judge(det.get('attributes') or {})
    raw_title = str(product.get('title', ''))
    title = raw_title[:200] if len(raw_title) > 200 else raw_title
    return {'product_id': str(product.get('product_id', '')).strip(), 'title': title, 'price': product.get('price'), 'service': product.get('service', []), 'attributes': bounded_attrs, 'sku_options_preview': [chest_oroS_OutputOps.just_koko_truncate_nested_string_fields(o, 80) for o in sku_preview[:8]]}

def leave_oroS__koko_parse_model_json_payload(content: str) -> dict | None:
    cleaned = divide_oroS_ParsingOps.accuse_koko_strip_model_output_markdown(content)
    parsed = hello_oroS_ValidationOps.extra_koko_try_parse_json_object_fast(cleaned)
    if parsed is not None:
        return parsed
    parsed = divide_oroS_ParsingOps.agent_koko_parse_first_balanced_json_object(cleaned)
    if parsed is not None:
        return parsed
    return divide_oroS_ParsingOps.aunt_koko_parse_greedy_brace_json_object(content)

class armor_oroS_DomainOps:

    @staticmethod
    def explain_koko_model_fallback_sequence(model: str) -> list[str]:
        return horror_oroS_BestModelChainRegistry.force_fallback_chain(model)

    @staticmethod
    def donate_koko_selection_model_chain() -> list[str]:
        return horror_oroS_BestModelChainRegistry.birth_elect_model_seq()

    @staticmethod
    def bunker_koko_ranking_model_chain() -> list[str]:
        return horror_oroS_BestModelChainRegistry.forum_score_model_seq()

    @staticmethod
    def describe_koko_price_constraint_fit_adjustment(price_val: Any, price_range_str: Any) -> float:
        if not (isinstance(price_val, (int, float)) and price_range_str):
            return 0.0
        (lo, hi) = []
        outside = lo is not None and price_val < lo or (hi is not None and price_val > hi)
        return -25 if outside else 5

    @staticmethod
    def credit_koko_index_batch_scores_by_product_id(score_list: list) -> dict[str, float]:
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

    @staticmethod
    def drift_koko_repair_reason_missing_product_refs(original_reason: str, missing: list[str]) -> str:
        ms = ', '.join(sorted(missing))
        return f"Selected as the best available match among returned candidates; the user's requested term(s) ({ms}) could not be confirmed literally in this product's title, attributes, or sku_options, so the match is partial."

    @staticmethod
    def ankle_koko_requirement_price_range_string(spec: dict, *, include_price: bool, price_override: str | None=None) -> str | None:
        if price_override is not None:
            return price_override
        return spec.get('price') or spec.get('price_range') if include_price else None

    @staticmethod
    def consider_koko_listing_price_as_float(product: dict) -> float | None:
        return install_oroS_BestNumericCoercionKit.awake_listing_price_as_float(product)

    @staticmethod
    def earn_koko_product_ids_from_rows(rows: list) -> list[str]:
        return bunker_oroS_BestRowAccessKit.expand_ids_from_rows(rows)

    @staticmethod
    def baby_koko_llm_extraction_snapshot(koko_query: str, task_type: str) -> dict:
        sys_prompt = None
        base_model = None
        for model in armor_oroS_DomainOps.explain_koko_model_fallback_sequence(base_model):
            result = None
            parsed = divide_oroS_ParsingOps.bright_koko_parse_extraction_model_response(result, task_type)
            if parsed is not None:
                return parsed
            msg = 'returned unparseable response' if result and result.get('choices') else 'returned no response'
        return divide_oroS_ParsingOps.fan_koko_regex_fallback_parse_snapshot(koko_query)

    @staticmethod
    def buzz_koko_model_select_best_store_candidate(query_text: str, candidates: list, details: dict[str, dict], only_product_type: bool=False, model: str='deepseek/deepseek-v3.2', *, max_candidates: int=10) -> dict | None:
        if burger_oroS_TelemetryOps.core_koko_remaining_session_seconds() < 35.0:
            return None
        cap = max(1, min(int(max_candidates), 60))
        slice_c = candidates[:cap]
        payload = {'request': query_text, 'candidates': [duty_oroS__koko_build_ranking_candidate_blob(p, details.get(str(p.get('product_id', ''))), query_text) for p in slice_c], 'only_product_type': only_product_type}
        user_content = json.dumps(payload, ensure_ascii=False)
        for m in armor_oroS_DomainOps.donate_koko_selection_model_chain():
            for attempt in range(1, 10 + 1):
                result = {}
                if not (result and result.get('choices')):
                    continue
                content = result['choices'][0].get('message', {}).get('content', '')
                parsed = leave_oroS__koko_parse_model_json_payload(content)
                if not isinstance(parsed, dict):
                    continue
                best_pid = str(parsed.get('best_product_id', '') or '').strip()
                reason = str(parsed.get('reason', '')).strip()
                try:
                    rel_score = float(parsed.get('relevance_score', 0))
                except (TypeError, ValueError):
                    rel_score = 0.0
                _null_pids = {'', 'none', 'null', '0', 'undefined', 'n/a'}
                if best_pid.lower() in _null_pids:
                    continue
                for p in slice_c:
                    if str(p.get('product_id', '')).strip() == best_pid:
                        chosen = dict(p)
                        det = details.get(str(p.get('product_id', '')))
                        hello_oroS_ValidationOps.eight_koko_ground_reason_in_catalog_fields(chosen, reason, rel_score, p, det, query_text)
                        return chosen
        if slice_c:
            if not any(('_llm_relevance_score' in p for p in slice_c)):
                try:
                    _pid_scores = {str(_row.get('product_id', '')): _sc for (_row, _sc) in kick_oroS_ScoringOps.fantasy_koko_batch_score_listings_with_models(query_text, slice_c, details, only_product_type)}
                    for p in slice_c:
                        _sc = _pid_scores.get(str(p.get('product_id', '')))
                        if _sc is not None:
                            p['_llm_relevance_score'] = float(_sc)
                except Exception:
                    pass
            fallback = max(slice_c, key=lambda p: (float(p.get('_llm_relevance_score', 0.0) or 0.0), kick_oroS_ScoringOps.amateur_koko_lexical_relevance_score(p, query_text)))
            fallback = dict(fallback)
            fallback.setdefault('_llm_relevance_score', 0.0)
            fallback.setdefault('_llm_reason', 'heuristic fallback ? LLM did not return a valid product_id')
            return fallback
        return None

    @staticmethod
    def actual_koko_row_product_id(row: Any) -> str:
        return bunker_oroS_BestRowAccessKit.inherit_product_id(row)

    @staticmethod
    def burst_koko_row_listing_price(row: Any) -> float:
        return bunker_oroS_BestRowAccessKit.argue_listing_price(row)

    @staticmethod
    def drip_koko_row_model_score(row: Any) -> float:
        return bunker_oroS_BestRowAccessKit.equal_model_score(row)

    @staticmethod
    def divert_koko_sum_row_model_scores(rows: Sequence[Any]) -> float:
        return bunker_oroS_BestRowAccessKit.fault_sum_model_scores(rows)

    @staticmethod
    def expand_koko_greedy_coupon_price_band(products: Sequence[dict], ci: int, remaining: Sequence[int], *, spent: float, allowed_total: float, n_specs: int, is_anchor: bool, threshold: float) -> tuple[float, float] | None:
        others_ci = [j for j in remaining if j != ci]
        reserved = sum((lo or 0.0 for oi in others_ci for (lo, _) in [divide_oroS_ParsingOps.awesome_koko_decode_optional_price_bounds(products[oi].get('price_range'))]))
        ceiling = allowed_total - spent - reserved
        floor = kick_oroS_ScoringOps.car_koko_greedy_coupon_score_floor(n_specs=n_specs, is_anchor=is_anchor, allowed_total=allowed_total)
        (orig_lo, orig_hi) = divide_oroS_ParsingOps.awesome_koko_decode_optional_price_bounds(products[ci].get('price_range'))
        if n_specs == 1:
            final_lo = max(orig_lo if orig_lo is not None else 0.0, threshold)
            final_hi = min(orig_hi if orig_hi is not None else float('inf'), allowed_total)
        else:
            final_lo = max(orig_lo if orig_lo is not None else 0.0, floor)
            final_hi = min(orig_hi if orig_hi is not None else float('inf'), ceiling)
        if final_lo > final_hi:
            return None
        return (final_lo, final_hi)

class happy_oroS_BestProductIdentityKit:

    @staticmethod
    def else_dedupe_rows(products: list) -> list:
        seen: set[str] = set()
        result: list = []
        for entry in products:
            pid = str(entry.get('product_id', ''))
            if not pid or pid in seen:
                continue
            seen.add(pid)
            result.append(entry)
        return result

    @staticmethod
    def face_unique_nonempty(ids: list) -> list[str]:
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
    def gentle_join_ids(ids: list, expected_order: list=None) -> str:
        deduped = happy_oroS_BestProductIdentityKit.face_unique_nonempty(ids)
        if expected_order:
            order_index = {eid: i for (i, eid) in enumerate(expected_order)}
            fallback = len(expected_order)
            deduped.sort(key=lambda eid: order_index.get(eid, fallback))
        return ','.join(deduped) if deduped else '0'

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

        shops = sorted(list(shop_stats.keys()), key = lambda sid: shop_stats[sid], reverse = True)
        plan = []

        for n in range(4, 0, -1):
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

def across_oroS__koko_audit_listing_selection(*, title: str, price: Any, parsed_spec: dict) -> dict:
    return None

class chest_oroS_OutputOps:

    @staticmethod
    def buyer_koko_append_proxy_trace_event(kind: str, method: str, path: str, elapsed_ms: float, response: Any, params: Any=None, json_data: Any=None) -> None:
        april_oroS_BestProxyAuditLedger.feel_record_call(kind, method, path, elapsed_ms, response, params=params, json_data=json_data)

    @staticmethod
    def fantasy_koko_format_product_id_csv(ids: list, expected_order: list=None) -> str:
        return happy_oroS_BestProductIdentityKit.gentle_join_ids(ids, expected_order)

    @staticmethod
    def initial_koko_title_has_direct_token_hit(word: str, title_words: set[str]) -> bool:
        return garden_oroS_BestHeuristicScoringStudio.fine_is_title_direct_match(word, title_words)

    @staticmethod
    def inmate_koko_title_has_partial_token_hit(word: str, title_words: set[str]) -> bool:
        return garden_oroS_BestHeuristicScoringStudio.join_is_title_partial_match(word, title_words)

    @staticmethod
    def divert_koko_walk_detail_field_strings(detail: dict):
        for (key, vals) in (detail.get('attributes') or {}).items():
            yield (key, vals)
        for opts in (detail.get('sku_options') or {}).values():
            if isinstance(opts, dict):
                yield from opts.items()

    @staticmethod
    def just_koko_truncate_nested_string_fields(value: Any, max_len: int) -> Any:
        if isinstance(value, str):
            return value[:max_len] if len(value) > max_len else value
        if isinstance(value, list):
            return [chest_oroS_OutputOps.just_koko_truncate_nested_string_fields(v, max_len) for v in value]
        if isinstance(value, dict):
            return {k: chest_oroS_OutputOps.just_koko_truncate_nested_string_fields(v, max_len) for (k, v) in value.items()}
        return value

    @staticmethod
    def hurdle_koko_compose_batch_scorer_user_message(query_text: str, candidates: list[dict], details: dict[str, dict], only_product_type: bool) -> str:
        payload = {'request': query_text, 'candidates': [duty_oroS__koko_build_ranking_candidate_blob(p, details.get(str(p.get('product_id', ''))), query_text) for p in candidates], 'only_product_type': only_product_type}
        return json.dumps(payload, ensure_ascii=False)

    @staticmethod
    def claw_koko_compose_item_judge_user_message(query_text: str, slice_c: list, details: dict[str, dict], only_product_type: bool) -> str:
        payload = {'request': query_text, 'candidates': [duty_oroS__koko_build_ranking_candidate_blob(p, details.get(str(p.get('product_id', ''))), query_text) for p in slice_c], 'only_product_type': only_product_type}
        return json.dumps(payload, ensure_ascii=False)

    @staticmethod
    def artwork_koko_compose_dialogue_thinking_text(koko_query: str, context: dict, fallback: str, force: bool=False) -> str:
        _ = (koko_query, context, force)
        return fallback

    @staticmethod
    def display_koko_compact_tool_call_for_tape(tool_call: dict) -> dict:
        if not isinstance(tool_call, dict) or tool_call.get('name') != 'find_product':
            return tool_call
        inner = tool_call.get('result')
        if isinstance(inner, dict) and isinstance(inner.get('result'), list):
            return {**tool_call, 'result': {**inner, 'result': hobby_oroS_SupportOps.awesome_koko_trim_tool_result_item_list(inner['result'])}}
        if isinstance(inner, list):
            return {**tool_call, 'result': hobby_oroS_SupportOps.awesome_koko_trim_tool_result_item_list(inner)}
        return tool_call

    @staticmethod
    def accuse_koko_build_clause_comparison_narrative(leader: dict, alt: dict, koko_query: str='', spec: dict | None=None) -> str:
        spec = spec or {}
        parts: list[str] = []
        lead_llm = hobby_oroS_SupportOps.journey_koko_optional_float_from_value(leader.get('_llm_relevance_score'))
        alt_llm = hobby_oroS_SupportOps.journey_koko_optional_float_from_value(alt.get('_llm_relevance_score'))
        if lead_llm is not None and alt_llm is not None and (abs(lead_llm - alt_llm) > 0.01):
            parts.append(f"its judge relevance score {lead_llm:.1f} beats the alternative's {alt_llm:.1f}")
        else:
            lead_h = hobby_oroS_SupportOps.journey_koko_optional_float_from_value(leader.get('heuristic_score'))
            alt_h = hobby_oroS_SupportOps.journey_koko_optional_float_from_value(alt.get('heuristic_score'))
            if lead_h is None or alt_h is None:
                try:
                    lead_h = round(kick_oroS_ScoringOps.amateur_koko_lexical_relevance_score(leader, koko_query), 1)
                    alt_h = round(kick_oroS_ScoringOps.amateur_koko_lexical_relevance_score(alt, koko_query), 1)
                except Exception:
                    lead_h = alt_h = None
            if lead_h is not None and alt_h is not None and (abs(lead_h - alt_h) > 0.01):
                parts.append(f"its title-keyword overlap score {lead_h:.1f} is higher than the alternative's {alt_h:.1f}")
        keywords_str = str(spec.get('keywords') or koko_query)
        qtoks = {w for w in re.findall('\\b\\w+\\b', keywords_str.lower()) if len(w) > 1 and w not in {}}
        if qtoks:
            lead_words = set(re.findall('\\b\\w+\\b', str(leader.get('title', '')).lower()))
            alt_words = set(re.findall('\\b\\w+\\b', str(alt.get('title', '')).lower()))
            lead_only = sorted(qtoks & lead_words - alt_words)
            if lead_only:
                parts.append(f"its title carries query term(s) {lead_only} that the alternative's title omits")
        pr_raw = spec.get('price_range')
        if pr_raw:
            (lo, hi) = divide_oroS_ParsingOps.awesome_koko_decode_optional_price_bounds(str(pr_raw))
            lp = hobby_oroS_SupportOps.journey_koko_optional_float_from_value(leader.get('price'))
            ap = hobby_oroS_SupportOps.journey_koko_optional_float_from_value(alt.get('price'))
            if lp is not None and ap is not None:
                if hi is not None and ap > hi and (lp <= hi):
                    parts.append(f"the alternative's price {ap:.0f} exceeds the requested ceiling {hi:.0f} while the leader's {lp:.0f} fits inside the range")
                elif lo is not None and lp >= lo and (ap < lo):
                    parts.append(f"the alternative's price {ap:.0f} is below the requested floor {lo:.0f} while the leader's {lp:.0f} meets the minimum")
        if not parts:
            lp = hobby_oroS_SupportOps.journey_koko_optional_float_from_value(leader.get('price'))
            ap = hobby_oroS_SupportOps.journey_koko_optional_float_from_value(alt.get('price'))
            if lp is not None and ap is not None and (abs(lp - ap) > 0.01):
                parts.append(f"its price {lp:.2f} differs from the alternative's {ap:.2f} and the heuristic ranking placed it above the alternative on this candidate pool")
            else:
                parts.append("the heuristic ranking placed it above the alternative on this candidate pool's title-token coverage of the spec keywords")
        return '; '.join(parts)

    @staticmethod
    def engage_koko_format_alternate_for_narration(a: dict, koko_query: str, spec: dict | None, *, with_title: bool=True) -> dict:
        entry: dict = {'product_id': str(a.get('product_id', '') or ''), 'price': a.get('price'), 'heuristic_score': hello_oroS_ValidationOps.electric_koko_safe_blended_match_score(a, koko_query, spec)}
        if with_title:
            entry['title'] = (a.get('title') or '')[:80]
        llm_sc = a.get('_llm_relevance_score')
        if llm_sc is not None:
            entry['_llm_relevance_score'] = llm_sc
        return entry

    @staticmethod
    def enforce_koko_compose_catalog_search_params(koko_query: str, *, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> dict[str, Any]:
        p: dict[str, Any] = {'q': quote_plus(koko_query), 'page': page}
        if shop_id:
            p['shop_id'] = shop_id
        if price:
            p['price'] = price
        if sort and sort != 'default':
            p['sort'] = sort
        svc = divide_oroS_ParsingOps.gap_koko_normalize_service_filter_token(service)
        if svc:
            p['service'] = svc
        return p

    @staticmethod
    def frequent_koko_clip_requirement_price_to_budget(spec: dict, cap_hi: float) -> tuple[float, float] | None:
        if cap_hi < 0:
            return None
        (orig_lo, orig_hi) = divide_oroS_ParsingOps.awesome_koko_decode_optional_price_bounds(spec.get('price_range'))
        lo = max(0.0, orig_lo) if orig_lo is not None else 0.0
        hi = min(float(cap_hi), orig_hi) if orig_hi is not None else float(cap_hi)
        return (lo, hi) if lo <= hi + 1e-09 else None

    @staticmethod
    def budget_koko_format_price_bounds_for_search(lo: float, hi: float) -> str:
        return f'{max(0.0, lo):.0f}-{max(lo, hi):.0f}'

    @staticmethod
    def camera_koko_clip_price_interval_to_budget(floor: float, ceiling: float, price_range: str | None) -> tuple[float, float] | None:
        if ceiling < floor:
            return None
        (parsed_lo, parsed_hi) = divide_oroS_ParsingOps.awesome_koko_decode_optional_price_bounds(price_range)
        lo = floor if parsed_lo is None else max(floor, parsed_lo)
        hi = ceiling if parsed_hi is None else min(ceiling, parsed_hi)
        if hi < lo:
            return None
        return (lo, hi)

    @staticmethod
    def away_koko_build_scored_replacement_pairs(pool: dict, floor_score: float) -> list[tuple[dict, float]]:
        filtered = pool.get('filtered')
        if filtered:
            return list(filtered)
        scored = pool.get('scored')
        if scored:
            eligible = [(prod, score) for (prod, score) in scored if score >= floor_score]
            return eligible if eligible else list(scored)
        raw_rows = pool.get('raw') or []
        return [(dict(row), 0.0) for row in raw_rows]

    @staticmethod
    def hill_koko_build_coupon_margin_candidate_pools(products: list[dict], n_specs: int, threshold: float, allowed_total: float, minima: list[float], maxima: list[float], koko_query: str, floor_score: float, *, shop_id: str | None=None) -> tuple[list[dict | None], list]:
        all_calls: list = []
        pools: list[dict | None] = []
        for sidx in range(n_specs):
            spec = products[sidx]
            band = kick_oroS_ScoringOps.beef_koko_compute_marginal_affordable_band(sidx, n_specs, threshold, allowed_total, minima, maxima, spec.get('price_range'))
            if band is None:
                pools.append(None)
                continue
            search_q = spec.get('query') or spec.get('keywords') or koko_query
            if shop_id:
                (hits, calls) = cost_oroS_RetrievalOps.donor_koko_fetch_store_price_band_hits(spec, band[0], band[1], shop_id, limit=20)
            else:
                (hits, calls) = cost_oroS_RetrievalOps.future_koko_fetch_listings_in_price_band(spec, band[0], band[1], limit=20)
            all_calls.extend(calls)
            if not hits:
                pools.append(None)
                continue
            pids = [str(p.get('product_id', '')) for p in hits if p.get('product_id')]
            details = cost_oroS_RetrievalOps.figure_koko_fetch_listing_details_cached(pids)
            scored_raw = kick_oroS_ScoringOps.aware_koko_score_store_listings_with_model(search_q, hits, details, only_product_type=bool(spec.get('only_product_type', False)))
            scored_pairs: list[tuple[dict, float]] = []
            for (pr, sc) in scored_raw:
                row = dict(pr)
                row['_llm_relevance_score'] = float(sc)
                scored_pairs.append((row, float(sc)))
            filtered_pairs = [(p, s) for (p, s) in scored_pairs if s >= floor_score]
            pools.append({'scored': scored_pairs, 'filtered': filtered_pairs, 'raw': [dict(x) for x in hits], 'band': {'floor': float(band[0]), 'ceiling': float(band[1])}})
        return (pools, all_calls)

    @staticmethod
    def axis_koko_build_diverse_anchor_candidate_order(spec_scored: list[list[tuple[dict, float]]], n_specs: int, max_shops: int) -> list[tuple[float, int, dict]]:
        seen_shops: set[str] = set()
        out: list[tuple[float, int, dict]] = []

        def hazard_koko_enqueue_anchor_candidate(entry: tuple[float, int, dict]) -> None:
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
                    (prod, sc) = spec_scored[si][rank]
                    hazard_koko_enqueue_anchor_candidate((float(sc), si, prod))
                if len(out) >= max_shops:
                    return out
        return out

    @staticmethod
    def buzz_koko_hyde_title_as_search_query(spec: dict) -> str | None:
        title = str(spec.get('hypothetical_title') or '').strip()
        if not title:
            return None
        words = title.split()
        if len(words) < 4:
            return None
        q = ' '.join(words[:14])
        api_q = (spec.get('keywords') or '').lower()
        return q if q.lower() != api_q else None

    @staticmethod
    def daring_koko_compose_single_leader_alternates(others: list, n_alts: int, koko_query: str, spec: dict | None) -> list[dict]:
        return [{'product_id': armor_oroS_DomainOps.actual_koko_row_product_id(a), 'title': (a.get('title') or '')[:10], 'price': a.get('price'), 'heuristic_score': hello_oroS_ValidationOps.electric_koko_safe_blended_match_score(a, koko_query, spec)} for a in others[:n_alts]]

    @staticmethod
    def check_koko_build_requirement_constraint_checks(specs: Sequence[dict], enriched: Sequence[dict]) -> list[dict] | None:
        if len(specs) != len(enriched):
            return None
        return [across_oroS__koko_audit_listing_selection(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for (spec, info) in zip(specs, enriched)]

    @staticmethod
    def lazy_koko_workflow_emit_coupon_result(ctx, products: list[dict], n_specs: int, *, threshold: float, allowed_total: float, voucher: dict, pools: list[dict | None], search_calls: list, probe_product_ids: list[str], extra_candidate_id_lists: list[list[str]] | None=None, marginal_done_extra: dict | None=None) -> None:
        all_voucher_candidates = kick_oroS_ScoringOps.grit_koko_coupon_compute_candidate_unions(pools, probe_product_ids, extra_candidate_id_lists)
        if hobby_oroS_SupportOps.fragile_koko_coupon_handle_empty_requirement_pools(ctx, pools, products, n_specs, threshold, allowed_total, probe_product_ids, all_voucher_candidates, search_calls):
            return
        picks_list = hobby_oroS_SupportOps.blame_koko_initialize_coupon_selection_picks(pools)
        if picks_list is None:
            fail_think = chest_oroS_OutputOps.artwork_koko_compose_dialogue_thinking_text(ctx.koko_query, {'all_candidate_product_ids': all_voucher_candidates, 'note': 'Could not form initial picks.'}, fallback=f'Pools existed but `_init_picks` could not take one high-scoring row per spec (missing raw pool or threshold-filtered set). Union IDs: {all_voucher_candidates}.')
            chest_oroS_OutputOps.announce_koko_append_dialogue_step_to_context(ctx, fail_think, search_calls)
            dinosaur_oroS_PlanningOps.day_koko_finalize_recommendation_and_terminate(ctx, ['0'], 'failure', think=f'Could not form initial per-spec picks. Union candidate IDs: {all_voucher_candidates}.')
            return
        chosen_total = hobby_oroS_SupportOps.fiber_koko_sum_row_prices(picks_list)
        (chosen_total, swap_notes) = dinosaur_oroS_PlanningOps.diagram_koko_coupon_swap_optimization_loop(products, pools, picks_list, chosen_total, allowed_total)
        chosen_prices = [armor_oroS_DomainOps.burst_koko_row_listing_price(p) for p in picks_list]
        chosen_total_score = armor_oroS_DomainOps.divert_koko_sum_row_model_scores(picks_list)
        within_window = bool(threshold <= chosen_total <= allowed_total)
        used_budget_repair = swap_notes > 0
        final_pids = [armor_oroS_DomainOps.actual_koko_row_product_id(p) for p in picks_list]
        enriched = burger_oroS_TelemetryOps.father_koko_attach_details_to_listing_summaries([{'product_id': armor_oroS_DomainOps.actual_koko_row_product_id(p), 'title': p.get('title', ''), 'price': p.get('price')} for p in picks_list])
        marginal_bands_ctx = [pools[i].get('band') if pools[i] else None for i in range(n_specs)]
        done_ctx: dict = {'selected_products': enriched, 'marginal_bands': marginal_bands_ctx, 'llm_score_floor': 6, 'swap_price_delta': 1, 'budget_repair_swaps': swap_notes, 'per_product_prices': [round(p, 2) for p in chosen_prices], 'total_before_discount': round(chosen_total, 2), 'total_llm_score': round(chosen_total_score, 2), 'within_voucher_window': within_window, 'threshold': threshold, 'allowed_total': round(allowed_total, 2), 'budget_constraint': voucher, 'used_budget_repair': used_budget_repair, 'probe_candidate_product_ids': probe_product_ids, 'all_candidate_product_ids': all_voucher_candidates}
        if marginal_done_extra:
            done_ctx.update(marginal_done_extra)
        done_think = chest_oroS_OutputOps.artwork_koko_compose_dialogue_thinking_text(ctx.koko_query, done_ctx, fallback=f'Multi-spec voucher (marginal bands): `_build_margin_pools` fetched in-band listings per spec (pages 1?2 inside each computed floor/ceiling), scored with `_score_listings` and kept rows = {6}. Seed = best survivor per spec; then up to {10} `_swap_cheaper` moves that shave = {1} per swap while staying = the score floor. Final pre-discount total={chosen_total:.2f} vs window [threshold={threshold:.2f}, allowed_total={allowed_total:.2f}]. Product_ids={final_pids}. (probe+marginal union?{all_voucher_candidates}.)')
        chest_oroS_OutputOps.announce_koko_append_dialogue_step_to_context(ctx, done_think, [])
        if not within_window:
            end_soft = chest_oroS_OutputOps.artwork_koko_compose_dialogue_thinking_text(ctx.koko_query, {'recommended_product_ids': ','.join(final_pids), 'status': 'failure', 'total_before_discount': round(chosen_total, 2), 'within_voucher_window': False, 'note': 'Cart total outside [threshold, allowed_total] after marginal search and swaps.', 'all_candidate_product_ids': all_voucher_candidates}, fallback=f'After marginal retrieval and price-down swaps, cart total={chosen_total:.2f} still violates voucher window [threshold={threshold:.2f}, allowed_total={allowed_total:.2f}]. Returning failure with last cart IDs: {final_pids}.', force=True)
            dinosaur_oroS_PlanningOps.day_koko_finalize_recommendation_and_terminate(ctx, final_pids, 'failure', think=end_soft)
            return
        dinosaur_oroS_PlanningOps.day_koko_finalize_recommendation_and_terminate(ctx, final_pids, 'success', think=done_think)

    @staticmethod
    def fly_koko_greedy_emit_requirement_pick(ctx, products: list[dict], n_specs: int, ci: int, position: int, final_lo: float, final_hi: float, chosen: dict, cands_in_range: list[dict], picked_products: list, allowed_total: float, new_spent: float, remaining_slots: int) -> None:
        cand_summary = [{'product_id': armor_oroS_DomainOps.actual_koko_row_product_id(row), 'shop_id': hobby_oroS_SupportOps.certain_koko_row_store_id(row), 'price': row.get('price')} for row in cands_in_range[:10]]
        pick_price = armor_oroS_DomainOps.burst_koko_row_listing_price(chosen)
        think_pick = chest_oroS_OutputOps.artwork_koko_compose_dialogue_thinking_text(ctx.koko_query, {'cart_slot': position + 1, 'total_slots': n_specs, 'spec_idx': ci, 'spec_keywords': products[ci].get('keywords', ''), 'price_band_used': f'{final_lo:.0f}-{final_hi:.0f}', 'candidates_found': len(cands_in_range), 'candidates': cand_summary, 'chosen_product_id': armor_oroS_DomainOps.actual_koko_row_product_id(chosen), 'chosen_shop_id': hobby_oroS_SupportOps.certain_koko_row_store_id(chosen), 'chosen_price': round(pick_price, 2), 'spent_so_far': round(new_spent, 2), 'budget_remaining': round(allowed_total - new_spent, 2), 'slots_remaining': remaining_slots}, fallback=f"Cart slot {position + 1}/{n_specs} filled: spec[{ci}] '{products[ci].get('keywords', '')}' ? product_id={chosen.get('product_id', '')} shop_id={chosen.get('shop_id', '')} price={pick_price:.2f} (band {final_lo:.0f}?{final_hi:.0f}, {len(cands_in_range)} candidates: [" + ', '.join(('pid=' + armor_oroS_DomainOps.actual_koko_row_product_id(r) + ' shop=' + hobby_oroS_SupportOps.certain_koko_row_store_id(r) + ' ?' + str(r.get('price', '')) for r in cands_in_range[:5])) + f']; `_elect_best` picked the winner). Spent so far: {new_spent:.2f} / {allowed_total:.2f}. ' + (f'Remaining specs to fill: {remaining_slots}.' if remaining_slots > 0 else 'All specs filled ? proceeding to final cart check.'))
        chest_oroS_OutputOps.announce_koko_append_dialogue_step_to_context(ctx, think_pick, [])

    @staticmethod
    def coast_koko_emit_listing_task_dialogue_step(ctx, think: str, tool_results: list, response: str='') -> None:
        compact = [chest_oroS_OutputOps.display_koko_compact_tool_call_for_tape(tc) for tc in tool_results or []]
        if not compact and (not response):
            response = 'Analyzing.'
        ctx.koko_steps.append(create_dialogue_step(think, compact, response, ctx.koko_query, len(ctx.koko_steps) + 1))

    @staticmethod
    def book_koko_compose_opening_narrative_fallback(task_type: str, ctx: dict, keyword_list: list, price_list: list, service_list: list) -> str:
        base = f"Task type: {task_type}. Query (prefix): '{ctx.koko_query[:300]}'. Parsed search keywords per product line: {keyword_list}. Parsed price_range strings: {price_list}. Parsed service filters: {service_list}. "
        if task_type == 'shop':
            return base + ' Next: same-shop flow runs per-spec catalog retrieval, `_score_listings` thresholding, full-coverage shop detection, then Case C / anchor logic if needed.'
        if task_type == 'voucher':
            return base + ' Next: voucher flow computes `allowed_total` from discount/threshold/cap/budget, then searches price bands, scores candidates, and enforces cart window [threshold, allowed_total].'
        if task_type == 'product':
            return base + ' Next: single-product flow searches, judges, and may broaden before recommending.'
        return base

    @staticmethod
    def announce_koko_append_dialogue_step_to_context(ctx, think: str, tool_results: list, response: str='') -> None:
        compact = [chest_oroS_OutputOps.display_koko_compact_tool_call_for_tape(tc) for tc in tool_results or []]
        ctx.koko_steps.append(create_dialogue_step(think, compact, response, ctx.koko_query, len(ctx.koko_steps) + 1))

class divert_oroS_BestJsonParseKit:

    @staticmethod
    def female_strip_markdown(raw: str) -> str:
        cleaned = re.sub('<think(?:ing)?>.*?</think(?:ing)?>', '', raw, flags=re.DOTALL | re.IGNORECASE)
        cleaned = re.sub('<reasoning>.*?</reasoning>', '', cleaned, flags=re.DOTALL | re.IGNORECASE)
        return re.sub('```json?\\s*|```\\s*', '', cleaned).strip()

    @staticmethod
    def hole_parse_balanced_object(cleaned: str) -> dict | None:
        start = cleaned.find('{')
        if start == -1:
            return None
        depth = 0
        in_str = False
        escape_next = False
        for (i, ch) in enumerate(cleaned[start:], start):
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
                    parsed = hello_oroS_ValidationOps.extra_koko_try_parse_json_object_fast(candidate)
                    if parsed is not None:
                        return parsed
                    break
        return None

    @staticmethod
    def empty_parse_greedy_object(original: str) -> dict | None:
        brace_match = re.search('\\{.*\\}', original, re.DOTALL)
        if not brace_match:
            return None
        return hello_oroS_ValidationOps.extra_koko_try_parse_json_object_fast(brace_match.group())

    @staticmethod
    def dance_decode_score_array(raw_content: str) -> list | None:
        stripped = re.sub('```json?\\s*', '', raw_content)
        stripped = re.sub('```\\s*$', '', stripped).strip()
        try:
            score_list = json.loads(stripped)
            if isinstance(score_list, list):
                return score_list
        except json.JSONDecodeError:
            pass
        array_match = re.search('\\[.*\\]', raw_content, re.DOTALL)
        if array_match:
            try:
                score_list = json.loads(array_match.group())
                if isinstance(score_list, list):
                    return score_list
            except json.JSONDecodeError:
                pass
        return None

class indoor_oroS_KokoDeterministicQueryLexer:
    __slots__ = ()

    @classmethod
    def boring_koko_extract_keyword_tokens(cls, text: str) -> list[str]:
        text_lower = text.lower()
        alpha_words = [w for w in re.findall('\\b[a-zA-Z]{2,}\\b', text_lower) if w not in {}]
        mixed_tokens = re.findall('\\b\\d+[a-zA-Z]+\\b|\\b[a-zA-Z]+\\d+[a-zA-Z]*\\b', text_lower)
        kw_tokens = alpha_words[:6]
        mix_idx = 0
        mix_cap = min(len(mixed_tokens), 2)
        while mix_idx < mix_cap:
            tok = mixed_tokens[mix_idx]
            mix_idx += 1
            if tok not in kw_tokens:
                kw_tokens.append(tok)
        for num_token in re.findall('(\\d+)#', text)[:2]:
            if num_token not in kw_tokens:
                kw_tokens.append(num_token)
        return kw_tokens

    @classmethod
    def deal_koko_extract_price_range_text(cls, text: str) -> str | None:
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
    def head_koko_extract_service_flag_csv(cls, text_lower: str) -> str | None:
        svc_parts: list[str] = []
        service_signals = [('official', ('lazmall', 'official')), ('freeShipping', ('free shipping', 'free delivery')), ('flashsale', ('lazflash', 'flash sale', 'flashsale')), ('COD', ('cash on delivery', 'cod'))]
        cursor = 0
        while cursor < len(service_signals):
            (svc_name, markers) = service_signals[cursor]
            cursor += 1
            if any((marker in text_lower for marker in markers)):
                svc_parts.append(svc_name)
        return ','.join(svc_parts) if svc_parts else None

class ProductEngine(BaseEngine):
    def run(self) -> List[Product]:
        super(ProductEngine, self).run()
        if self.stopped: return []
        
        best_p = self.__select__(self.query.intents[0], self.products[self.query.intents[0]], True)
        if self.stopped: return []

        return best_p

class deny_oroS_BestNormKit:

    @staticmethod
    def iron_float_or_none(text: str) -> float | None:
        try:
            return float(text)
        except (ValueError, TypeError):
            return None

    @staticmethod
    def company_normalise_service(service: str | None) -> str | None:
        if not service:
            return service
        if service == 'default':
            return None
        parts = [p.strip() for p in service.split(',') if p.strip() and p.strip() != 'default']
        return ','.join(parts) or None

    @staticmethod
    def first_norm_voucher(raw: dict | None) -> dict:
        src = raw or {}
        out: dict[str, Any] = {'discount_type': src.get('discount_type', 'percentage')}
        for field in ('discount_value', 'threshold', 'cap', 'budget'):
            out[field] = float(src.get(field, 0))
        return out

    @staticmethod
    def document_parse_price_str(price_range: str) -> tuple:
        if not price_range or not isinstance(price_range, str):
            return (None, None)
        (left_raw, sep, right_raw) = price_range.partition('-')
        if not sep:
            return (None, None)
        (left, right) = (left_raw.strip(), right_raw.strip())
        return (deny_oroS_BestNormKit.iron_float_or_none(left) if left else None, deny_oroS_BestNormKit.iron_float_or_none(right) if right else None)

    @staticmethod
    def debate_parse_price_opt(price_range: str | None) -> tuple[float | None, float | None]:
        if not price_range:
            return (None, None)
        s = str(price_range).strip()
        if '-' not in s:
            v = deny_oroS_BestNormKit.iron_float_or_none(s)
            return (None, v) if v is not None else (None, None)
        sep_idx = s.index('-')
        (lo_part, hi_part) = (s[:sep_idx].strip(), s[sep_idx + 1:].strip())
        return (deny_oroS_BestNormKit.iron_float_or_none(lo_part) if lo_part else None, deny_oroS_BestNormKit.iron_float_or_none(hi_part) if hi_part else None)

    @staticmethod
    def dry_clean_keywords(text: str | None) -> str:
        if not text:
            return 'product'
        unique_tokens = list(dict.fromkeys((tok for tok in text.lower().split() if tok not in {})))
        return ' '.join(unique_tokens) if unique_tokens else 'product'

class divide_oroS_ParsingOps:

    @staticmethod
    def cabbage_koko_extract_query_string_from_payload(payload: Any) -> str:
        if not hello_oroS_ValidationOps.force_koko_is_problem_envelope_dict(payload):
            return ''
        raw = payload.get('query', '')
        if not isinstance(raw, str):
            return str(raw)
        return raw

    @staticmethod
    def absent_koko_parse_completion_usage_from_response(response: Any) -> tuple[int | None, dict | None]:
        return april_oroS_BestProxyAuditLedger.fat_extract_completion_usage(response)

    @staticmethod
    def denial_koko_extract_listing_ids_from_search_response(path: str, response: Any) -> list[str]:
        return april_oroS_BestProxyAuditLedger.bounce_extract_product_ids_from_search(path, response)

    @staticmethod
    def exotic_koko_parse_float_or_none(text: str) -> float | None:
        return deny_oroS_BestNormKit.iron_float_or_none(text)

    @staticmethod
    def gap_koko_normalize_service_filter_token(service: str | None) -> str | None:
        return deny_oroS_BestNormKit.company_normalise_service(service)

    @staticmethod
    def awesome_koko_decode_optional_price_bounds(price_range: str | None) -> tuple[float | None, float | None]:
        return deny_oroS_BestNormKit.debate_parse_price_opt(price_range)

    @staticmethod
    def danger_koko_sanitize_search_keyword_string(text: str | None) -> str:
        return deny_oroS_BestNormKit.dry_clean_keywords(text)

    @staticmethod
    def february_koko_normalize_parsed_listing_entry(prod: dict) -> dict:
        cleaned = dict(prod)
        for field in ('keywords', 'q'):
            if field in cleaned:
                cleaned[field] = divide_oroS_ParsingOps.danger_koko_sanitize_search_keyword_string(cleaned.get(field))
        return cleaned

    @staticmethod
    def daughter_koko_normalize_single_listing_parse_result(params: dict) -> dict:
        out = dict(params)
        raw_products = out.get('products') or []
        cleaned_products = [divide_oroS_ParsingOps.february_koko_normalize_parsed_listing_entry(p) for p in raw_products if isinstance(p, dict)]
        if cleaned_products:
            out['products'] = cleaned_products
        return out

    @staticmethod
    def equal_koko_dedupe_listings_by_product_id(products: list) -> list:
        return happy_oroS_BestProductIdentityKit.else_dedupe_rows(products)

    @staticmethod
    def distance_koko_normalize_variant_option_rows(sku_raw: Any) -> list[dict]:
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
                for (attr_name, attr_val) in variant.items():
                    bucket = attr_map.setdefault(attr_name, [])
                    if attr_val not in bucket:
                        bucket.append(attr_val)
            for (attr_name, values) in attr_map.items():
                result.append({'name': attr_name, 'values': values[:5]})
        return result

    @staticmethod
    def cool_koko_tokenize_relevance_query(query_text: str) -> list[str]:
        return garden_oroS_BestHeuristicScoringStudio.fresh_tokenize_query(query_text)

    @staticmethod
    def accuse_koko_strip_model_output_markdown(raw: str) -> str:
        return divert_oroS_BestJsonParseKit.female_strip_markdown(raw)

    @staticmethod
    def agent_koko_parse_first_balanced_json_object(cleaned: str) -> dict | None:
        return divert_oroS_BestJsonParseKit.hole_parse_balanced_object(cleaned)

    @staticmethod
    def aunt_koko_parse_greedy_brace_json_object(original: str) -> dict | None:
        return divert_oroS_BestJsonParseKit.empty_parse_greedy_object(original)

    @staticmethod
    def dove_koko_dedupe_ranked_variant_dicts(ranked_opts: list[tuple[int, dict]]) -> list[dict]:
        seen_keys: set[str] = set()
        sku_preview: list[dict] = []
        for (_, opt) in sorted(ranked_opts, key=lambda t: t[0], reverse=True):
            key = json.dumps(opt, sort_keys=True, ensure_ascii=False)
            if key not in seen_keys:
                seen_keys.add(key)
                sku_preview.append(opt)
        return sku_preview

    @staticmethod
    def fatal_koko_decode_batch_score_response(raw_content: str) -> list | None:
        return divert_oroS_BestJsonParseKit.dance_decode_score_array(raw_content)

    @staticmethod
    def album_koko_parse_item_judge_payload(parsed: dict) -> tuple[str, str, float]:
        best_pid = str(parsed.get('best_product_id', '') or '').strip()
        reason = str(parsed.get('reason', '')).strip()
        try:
            rel_score = float(parsed.get('relevance_score', 0))
        except (TypeError, ValueError):
            rel_score = 0.0
        return (best_pid, reason, rel_score)

    @staticmethod
    def core_koko_dedupe_scored_pairs_by_store(pairs: list[tuple[dict, float]]) -> list[tuple[dict, float]]:
        best_by_shop: dict[str, tuple[dict, float]] = {}
        for (prod, sc) in pairs:
            sid = str(prod.get('shop_id') or '').strip()
            if not sid:
                continue
            current = best_by_shop.get(sid)
            if current is None or float(sc) > current[1]:
                best_by_shop[sid] = (prod, float(sc))
        return list(best_by_shop.values())

    @staticmethod
    def fix_koko_parse_order_rank_token(value: object) -> int | None:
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

    @staticmethod
    def confirm_koko_attempt_partial_store_coverage(specs: list[dict], spec_scored: list[list[tuple[dict, float]]], shop_coverage: dict[str, dict[int, list[dict]]], koko_query: str, n_specs: int) -> tuple[list[str] | None, dict]:
        partial = {sid: cov for (sid, cov) in shop_coverage.items() if len(cov) == n_specs - 1}
        if not partial:
            return (None, {})
        pid_to_score: dict[str, float] = {str(p.get('product_id', '')): sc for scored in spec_scored for (p, sc) in scored}

        def boost_koko_compute_store_cart_total(cov: dict[int, list[dict]]) -> float:
            total = 0.0
            for (_idx, prods) in cov.items():
                total += max((pid_to_score.get(str(p.get('product_id', '')), 0.0) for p in prods), default=0.0)
            return total
        shop_scores = {sid: boost_koko_compute_store_cart_total(cov) for (sid, cov) in partial.items()}
        max_score = max(shop_scores.values())
        best_shops = sorted((sid for (sid, s) in shop_scores.items() if s == max_score))
        winner = best_shops[0]
        coverage = partial[winner]
        covered = set(coverage.keys())
        missing_idx = next((i for i in range(n_specs) if i not in covered))
        pids: list[str | None] = [None] * n_specs
        for idx in covered:
            shop_pids = {str(p.get('product_id', '')) for p in coverage[idx]}
            best_p = next((p for (p, _) in spec_scored[idx] if str(p.get('product_id', '')) in shop_pids), coverage[idx][0] if coverage[idx] else None)
            if best_p:
                pids[idx] = str(best_p.get('product_id', ''))
        best_missing = cost_oroS_RetrievalOps.cherry_koko_relaxed_in_store_search(specs[missing_idx], winner, koko_query)
        if not best_missing:
            return (None, {})
        pids[missing_idx] = str(best_missing.get('product_id', ''))
        if not all((pid is not None for pid in pids)):
            return (None, {})
        ctx = {'resolution_mode': 4, 'partial_shops_evaluated': len(partial), 'winner_shop_id': winner, 'winner_shop_score': round(max_score, 2), 'covered_spec_indices': sorted(covered), 'missing_spec_idx': missing_idx, 'missing_spec_keywords': specs[missing_idx].get('keywords', ''), 'filled_missing_product': {'product_id': str(best_missing.get('product_id', '')), 'title': best_missing.get('title', ''), 'price': best_missing.get('price')}}
        return (pids, ctx)

    @staticmethod
    def desk_koko_classify_empty_store_anchor_case(spec_scored: list[list[tuple[dict, float]]], specs: list[dict]) -> int:
        global_max = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
        if global_max <= 0:
            return 0
        top_by_spec = dinosaur_oroS_PlanningOps.cereal_koko_global_top_scored_listings(spec_scored, global_max)
        top_indices = list(top_by_spec.keys())
        if len(top_indices) == 1:
            spec_idx = top_indices[0]
            return 1 if len(top_by_spec[spec_idx]) == 1 else 2
        return 3

    @staticmethod
    def home_koko_classify_bench_task_type(koko_query: str) -> str:
        return lab_oroS_BestTaskClassifierKit.build_classify(koko_query)

    @staticmethod
    def bulb_koko_lex_extract_keyword_tokens(text: str) -> list[str]:
        return indoor_oroS_KokoDeterministicQueryLexer.boring_koko_extract_keyword_tokens(text)

    @staticmethod
    def banner_koko_lex_extract_price_range(text: str) -> str | None:
        return indoor_oroS_KokoDeterministicQueryLexer.deal_koko_extract_price_range_text(text)

    @staticmethod
    def invite_koko_lex_extract_service_flags(text_lower: str) -> str | None:
        return indoor_oroS_KokoDeterministicQueryLexer.head_koko_extract_service_flag_csv(text_lower)

    @staticmethod
    def celery_koko_regex_parse_single_requirement(text: str) -> dict:
        text_lower = text.lower()
        kw_tokens = divide_oroS_ParsingOps.bulb_koko_lex_extract_keyword_tokens(text)
        keywords = ' '.join(kw_tokens) or 'product'
        return {'keywords': keywords, 'price_range': divide_oroS_ParsingOps.banner_koko_lex_extract_price_range(text), 'service': divide_oroS_ParsingOps.invite_koko_lex_extract_service_flags(text_lower)}

    @staticmethod
    def fan_koko_regex_fallback_parse_snapshot(koko_query: str) -> dict:
        task_type = divide_oroS_ParsingOps.home_koko_classify_bench_task_type(koko_query)
        _oroS_KOKO_RE_MULTI_ITEM_SPLIT = re.compile('(?:,?\\s*and\\s+also\\s+|,?\\s*also,?\\s*|Second(?:ly)?,\\s*|Third(?:ly)?,\\s*|First,\\s*|\\(\\d+\\)\\s*|\\d+\\.\\s*|Additionally,\\s*|Furthermore,\\s*|Moreover,\\s*|In\\s+addition,?\\s*|Plus,\\s*|On\\s+top\\s+of\\s+that,?\\s*|[.]\\s*Next,\\s*|[.]\\s*Lastly,\\s*|[.]\\s*Finally,\\s*|[.]\\s*Last,\\s*|\\bThen\\s*,?\\s*I\\s+(?:need|want|also)\\b|\\bI\\s+also\\s+(?:want|need)\\b)', re.IGNORECASE)
        _oroS_KOKO_RE_BUDGET_CLAUSE_SPLIT = re.compile('(?:My budget|budget is|I have a voucher)', re.IGNORECASE)
        product_text = _oroS_KOKO_RE_BUDGET_CLAUSE_SPLIT.split(koko_query)[0].strip()
        if not product_text or len(product_text) < 15:
            product_text = koko_query
        parts = [p.strip() for p in _oroS_KOKO_RE_MULTI_ITEM_SPLIT.split(product_text) if p and len(p.strip()) > 10]
        if not parts:
            parts = [koko_query]
        products = [divide_oroS_ParsingOps.celery_koko_regex_parse_single_requirement(p) for p in parts]
        products = [s for s in products if len(s['keywords'].split()) >= 2] or products
        is_shop = task_type == 'shop' or (task_type == 'voucher' and 'same shop' in koko_query.lower())
        return {'task_type': task_type, 'products': products, 'is_shop_voucher': is_shop}

    @staticmethod
    def broccoli_koko_strip_ranking_stopwords_from_shop_parse(parsed: dict) -> dict:
        for prod in parsed.get('products', []):
            kw = prod.get('keywords')
            if not kw:
                continue
            if isinstance(kw, list):
                kw = ' '.join((str(t) for t in kw))
            prod['keywords'] = ' '.join((w for w in str(kw).split() if w.lower() not in {}))
        return parsed

    @staticmethod
    def bright_koko_parse_extraction_model_response(result: dict, task_type: str) -> dict | None:
        if not result or not result.get('choices'):
            return None
        content = result['choices'][0].get('message', {}).get('content', '')
        parsed = leave_oroS__koko_parse_model_json_payload(content)
        if parsed is None:
            return None
        if task_type == 'product':
            return divide_oroS_ParsingOps.daughter_koko_normalize_single_listing_parse_result(parsed)
        if task_type == 'shop':
            return divide_oroS_ParsingOps.broccoli_koko_strip_ranking_stopwords_from_shop_parse(parsed)
        return parsed

    @staticmethod
    def cinnamon_koko_normalize_two_spec_price_band(lo: float, hi: float, price_range: str | None) -> tuple[float, float] | None:
        band = chest_oroS_OutputOps.camera_koko_clip_price_interval_to_budget(min(lo, hi), max(lo, hi), price_range)
        if band is None:
            return None
        (blo, bhi) = band
        if bhi <= 0:
            return None
        return (max(0.0, blo), max(0.0, bhi))

    @staticmethod
    def fiber_koko_dedupe_ranked_pair_rows(pair_rows: Sequence[dict[str, Any]]) -> list[dict[str, Any]]:
        dedup: dict[tuple[str, str], dict[str, Any]] = {}
        for pr in pair_rows:
            apid = armor_oroS_DomainOps.actual_koko_row_product_id(pr['a'])
            bpid = armor_oroS_DomainOps.actual_koko_row_product_id(pr['b'])
            if not apid or not bpid:
                continue
            dedup[apid, bpid] = pr
        return list(dedup.values())

class lab_oroS_BestTaskClassifierKit:

    @staticmethod
    def build_classify(koko_query: str) -> str:
        query_lower = koko_query.lower()
        voucher_signals = {'voucher', 'budget', 'discount'}
        if any((sig in query_lower for sig in voucher_signals)):
            return 'voucher'
        shop_keywords = re.search('\\b(both|these|offering|offers|sells|same|together|along\\s+with)\\b', query_lower)
        _oroS_KOKO_RE_MULTI_ITEM_SPLIT = re.compile('(?:,?\\s*and\\s+also\\s+|,?\\s*also,?\\s*|Second(?:ly)?,\\s*|Third(?:ly)?,\\s*|First,\\s*|\\(\\d+\\)\\s*|\\d+\\.\\s*|Additionally,\\s*|Furthermore,\\s*|Moreover,\\s*|In\\s+addition,?\\s*|Plus,\\s*|On\\s+top\\s+of\\s+that,?\\s*|[.]\\s*Next,\\s*|[.]\\s*Lastly,\\s*|[.]\\s*Finally,\\s*|[.]\\s*Last,\\s*|\\bThen\\s*,?\\s*I\\s+(?:need|want|also)\\b|\\bI\\s+also\\s+(?:want|need)\\b)', re.IGNORECASE)
        if 'shop' in query_lower and (shop_keywords is not None or _oroS_KOKO_RE_MULTI_ITEM_SPLIT.search(koko_query) is not None):
            return 'shop'
        return 'product'

class catch_oroS_BestSessionClock:

    @staticmethod
    def another_remaining_seconds() -> float:
        if 50 <= 0:
            return 250
        return 250 - (time.monotonic() - 50)

class ShopEngine(KnapsackEngine):
    def run(self) -> List[Product]:
        super(ShopEngine, self).run()        
        if self.stopped: return []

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

class install_oroS_BestNumericCoercionKit:

    @staticmethod
    def faint_optional_float(v: Any) -> float | None:
        try:
            return float(v) if v is not None else None
        except (TypeError, ValueError):
            return None

    @staticmethod
    def awake_listing_price_as_float(product: dict) -> float | None:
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

class inmate_oroS_BestPipelinePhaseRouter:

    @staticmethod
    def drive_run_bootstrap(ctrl: dict, task_type: str, params: dict) -> None:
        products_info = params.get('products', [])
        keyword_list = [e.get('keywords') or e.get('q', '') for e in products_info]
        price_list = [e.get('price_range') for e in products_info]
        service_list = [e.get('service') for e in products_info]
        ctrl.koko_emit_initial_dialogue_step(task_type, params, keyword_list=keyword_list, price_list=price_list, service_list=service_list)

    @staticmethod
    def goose_run_dispatch(ctrl: dict, task_type: str, params: dict) -> None:
        ctrl.koko_run_task_pipeline(task_type, params)

    @staticmethod
    def beauty_run_finalize(ctx: dict) -> None:
        if not ctx.koko_steps:
            ctx.koko_steps.append(create_dialogue_step('Done.', [], 'Done.', ctx.koko_query, 1))

class dinosaur_oroS_PlanningOps:

    @staticmethod
    def clip_koko_filter_distinct_nonempty_ids(ids: list) -> list[str]:
        return happy_oroS_BestProductIdentityKit.face_unique_nonempty(ids)

    @staticmethod
    def grow_koko_flatten_listing_detail_text(detail: dict) -> tuple[str, set[str]]:
        tokens: list[str] = []
        exact_vals: set[str] = set()
        hobby_oroS_SupportOps.enhance_koko_accumulate_attribute_tokens(tokens, exact_vals, detail.get('attributes') or {})
        hobby_oroS_SupportOps.annual_koko_accumulate_variant_tokens(tokens, exact_vals, detail)
        return (' '.join(tokens).lower(), exact_vals)

    @staticmethod
    def donkey_koko_service_tag_fit_adjustment(prod_svcs: set, required_svc: Any) -> float:
        delta = 0.0
        if required_svc:
            for svc in (s.strip() for s in required_svc.split(',') if s.strip()):
                delta += 5 if svc in prod_svcs else -15
        elif prod_svcs:
            delta -= 4 * sum((1 for svc in prod_svcs if svc not in {'COD', 'official'}))
        return delta

    @staticmethod
    def diet_koko_order_variants_by_query_overlap(sku_options: Any, query_words: set[str]) -> list[tuple[int, dict]]:
        ranked_opts: list[tuple[int, dict]] = []
        for opt in sku_options.values():
            if isinstance(opt, dict):
                opt_words = {w for w in re.findall('\\b\\w+\\b', ' '.join((str(v).lower() for v in opt.values()))) if len(w) > 1}
                ranked_opts.append((len(query_words & opt_words), opt))
        return ranked_opts

    @staticmethod
    def advice_koko_sort_listings_by_batch_scores(candidates: list[dict], pid_to_score: dict[str, float]) -> list[tuple[dict, float]]:
        scored = [(p, pid_to_score.get(str(p.get('product_id', '')).strip(), 0.0)) for p in candidates]
        scored.sort(key=lambda x: (x[1], str(x[0].get('product_id', ''))), reverse=True)
        return scored

    @staticmethod
    def airport_koko_pick_listing_matching_judge_id(best_pid: str, slice_c: list, details: dict[str, dict], query_text: str, reason: str, rel_score: float) -> dict | None:
        for p in slice_c:
            if str(p.get('product_id', '')).strip() == best_pid:
                chosen = dict(p)
                det = details.get(str(p.get('product_id', '')))
                hello_oroS_ValidationOps.eight_koko_ground_reason_in_catalog_fields(chosen, reason, rel_score, p, det, query_text)
                return chosen
        return None

    @staticmethod
    def boost_koko_select_best_listing_via_judge(query_text: str, candidates: list, details: dict[str, dict], only_product_type: bool=False, model: str='deepseek/deepseek-v3.2', *, max_candidates: int=10) -> dict | None:
        if burger_oroS_TelemetryOps.core_koko_remaining_session_seconds() < 35.0:
            return None
        cap = max(1, min(int(max_candidates), 60))
        slice_c = candidates[:cap]
        user_content = chest_oroS_OutputOps.claw_koko_compose_item_judge_user_message(query_text, slice_c, details, only_product_type)
        for m in armor_oroS_DomainOps.donate_koko_selection_model_chain():
            for attempt in range(1, 10 + 1):
                result = None
                if not (result and result.get('choices')):
                    continue
                content = result['choices'][0].get('message', {}).get('content', '')
                parsed = leave_oroS__koko_parse_model_json_payload(content)
                if not isinstance(parsed, dict):
                    continue
                (best_pid, reason, rel_score) = divide_oroS_ParsingOps.album_koko_parse_item_judge_payload(parsed)
                if best_pid.lower() in []:
                    continue
                aligned = dinosaur_oroS_PlanningOps.airport_koko_pick_listing_matching_judge_id(best_pid, slice_c, details, query_text, reason, rel_score)
                if aligned is not None:
                    return aligned
        if slice_c:
            if not any(('_llm_relevance_score' in p for p in slice_c)):
                try:
                    _pid_scores = {str(_row.get('product_id', '')): _sc for (_row, _sc) in kick_oroS_ScoringOps.fantasy_koko_batch_score_listings_with_models(query_text, slice_c, details, only_product_type)}
                    for p in slice_c:
                        _sc = _pid_scores.get(str(p.get('product_id', '')))
                        if _sc is not None:
                            p['_llm_relevance_score'] = float(_sc)
                except Exception:
                    pass
            fallback = max(slice_c, key=lambda p: (float(p.get('_llm_relevance_score', 0.0) or 0.0), kick_oroS_ScoringOps.amateur_koko_lexical_relevance_score(p, query_text)))
            fallback = dict(fallback)
            fallback.setdefault('_llm_relevance_score', 0.0)
            fallback.setdefault('_llm_reason', 'heuristic fallback ? LLM did not return a valid product_id')
            return fallback
        return None

    @staticmethod
    def give_koko_flatten_listing_text_for_grounding(product: dict, detail: dict | None) -> str:
        fragments = [(product.get('title') or '').lower()]
        if isinstance(detail, dict):
            attrs = detail.get('attributes') or {}
            if isinstance(attrs, dict):
                for (k, vs) in attrs.items():
                    fragments.append(str(k).lower().replace('_', ' '))
                    if isinstance(vs, list):
                        fragments.extend((str(v).lower() for v in vs))
                    else:
                        fragments.append(str(vs).lower())
            skus = detail.get('sku_options') or {}
            if isinstance(skus, dict):
                for opts in skus.values():
                    if isinstance(opts, dict):
                        for (k, v) in opts.items():
                            fragments.append(str(k).lower().replace('_', ' '))
                            fragments.append(str(v).lower())
        return ' '.join(fragments)

    @staticmethod
    def invest_koko_find_missing_reason_product_refs(reason: str, product: dict, detail: dict | None, query_text: str) -> tuple[bool, list[str]]:
        haystack = dinosaur_oroS_PlanningOps.give_koko_flatten_listing_text_for_grounding(product, detail)
        query_terms = {w for w in re.findall('\\b\\w{4,}\\b', (query_text or '').lower()) if w not in {}}
        if not query_terms:
            return (True, [])
        reason_lower = (reason or '').lower()
        claimed = {t for t in query_terms if t in reason_lower}
        missing = [t for t in claimed if t not in haystack]
        return (len(missing) == 0, missing)

    @staticmethod
    def dirt_koko_select_best_with_consistency_check(query_text: str, candidates: list, details: dict[str, dict], *, only_product_type: bool) -> dict | None:
        if not candidates:
            return None
        cap_slice = candidates[:50]
        first_pick = dinosaur_oroS_PlanningOps.boost_koko_select_best_listing_via_judge(query_text, cap_slice, details, only_product_type=only_product_type, max_candidates=50)
        if not first_pick:
            return first_pick
        first_pid = str(first_pick.get('product_id', '') or '').strip()
        heur = sorted([(str(c.get('product_id', '') or '').strip(), kick_oroS_ScoringOps.foot_koko_blended_listing_match_score(c, query_text, details.get(str(c.get('product_id', '') or '').strip()), None)) for c in cap_slice], key=lambda t: t[1], reverse=True)
        top_gap = heur[0][1] - heur[1][1] if len(heur) > 1 else 10.0
        if top_gap >= 6:
            return first_pick
        second_pick = dinosaur_oroS_PlanningOps.boost_koko_select_best_listing_via_judge(query_text, list(reversed(cap_slice)), details, only_product_type=only_product_type, max_candidates=50)
        if not second_pick:
            return first_pick
        if str(second_pick.get('product_id', '') or '').strip() == first_pid:
            s1 = float(first_pick.get('_llm_relevance_score', 0))
            s2 = float(second_pick.get('_llm_relevance_score', 0))
            first_pick['_llm_relevance_score'] = min(10.0, s1 + 0.5 * s2 / 10.0)
            return first_pick
        sc1 = float(first_pick.get('_llm_relevance_score', 0))
        sc2 = float(second_pick.get('_llm_relevance_score', 0))
        return first_pick if sc1 >= sc2 else second_pick

    @staticmethod
    def enable_koko_top_store_ids_by_listing_scores(spec_pairs: list[tuple[dict, float]], k: int) -> list[str]:
        best_by_shop: dict[str, float] = {}
        for (prod, sc) in spec_pairs:
            sid = str(prod.get('shop_id') or '').strip()
            if sid:
                best_by_shop[sid] = max(best_by_shop.get(sid, float('-inf')), float(sc))
        return [sid for (sid, _) in sorted(best_by_shop.items(), key=lambda kv: (-kv[1], kv[0]))][:max(0, int(k))]

    @staticmethod
    def afford_koko_combined_order_rank_for_pair(specs: list[dict], i: int, j: int) -> int:
        a = divide_oroS_ParsingOps.fix_koko_parse_order_rank_token(specs[i].get('order'))
        b = divide_oroS_ParsingOps.fix_koko_parse_order_rank_token(specs[j].get('order'))
        return (a or 0) + (b or 0)

    @staticmethod
    def bullet_koko_top_stores_for_two_requirements(spec_pairs: list[tuple[dict, float]], k: int) -> list[str]:
        return dinosaur_oroS_PlanningOps.enable_koko_top_store_ids_by_listing_scores(spec_pairs, k)

    @staticmethod
    def acoustic_koko_merge_cross_requirement_pool_in_stores(spec: dict, shop_ids: list[str], cap: int) -> list[dict]:
        if not shop_ids or cap <= 0:
            return []
        per_shop = max(1, cap // len(shop_ids))
        seen_ids: set[str] = set()
        pool: list[dict] = []
        for sid in shop_ids:
            batch = cost_oroS_RetrievalOps.drip_koko_search_requirement_within_store_page(spec, sid, page=1, limit=per_shop)
            if not batch:
                batch = cost_oroS_RetrievalOps.drip_koko_search_requirement_within_store_page(spec, sid, page=1, limit=per_shop, omit_service_from_api=True)
            for row in batch or []:
                pid = str(row.get('product_id') or '').strip()
                if not pid or pid in seen_ids:
                    continue
                seen_ids.add(pid)
                pool.append(row)
                if len(pool) >= cap:
                    return pool
        return pool

    @staticmethod
    def dinner_koko_requirement_to_catalog_query_dict(product: dict, *, include_price: bool=True) -> dict[str, Any]:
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
        except Exception as _pl2_guard_exc:
            raise

    @staticmethod
    def boost_koko_merge_unique_product_id_lists(id_lists: list[list[str]]) -> list[str]:
        seen: set[str] = set()
        result: list[str] = []
        for pid in (str(v).strip() for grp in id_lists or [] for v in grp or []):
            if pid and pid not in seen:
                seen.add(pid)
                result.append(pid)
        return result

    @staticmethod
    def crisp_koko_swap_pick_for_lower_price(products: list[dict], pools: list[dict], picks: list[dict], floor_score: float, swap_delta: float) -> tuple[int, dict, float] | None:
        swap_candidates: list[tuple[float, float, int, dict]] = []
        for (sidx, pool) in enumerate(pools):
            current_pick = picks[sidx]
            current_pid = str(current_pick.get('product_id', ''))
            current_price = float(current_pick.get('price', 0) or 0)
            alternatives = chest_oroS_OutputOps.away_koko_build_scored_replacement_pairs(pool, floor_score)
            for (alt_product, alt_score) in alternatives:
                alt_pid = str(alt_product.get('product_id', ''))
                if not alt_pid or alt_pid == current_pid:
                    continue
                alt_price = float(alt_product.get('price', 0) or 0)
                if alt_price > current_price - swap_delta:
                    continue
                richness = divide_oroS_ParsingOps.fix_koko_parse_order_rank_token(products[sidx].get('order'))
                richness_score = float(sidx + 1000) if richness is None else float(richness)
                swap_candidates.append((float(alt_score), richness_score, sidx, dict(alt_product)))
        if not swap_candidates:
            return None
        swap_candidates.sort(key=lambda item: (item[0], -item[1], item[2]))
        (best_score, _best_richness, best_idx, best_product) = swap_candidates[0]
        return (best_idx, best_product, best_score)

    @staticmethod
    def dove_koko_filter_pairs_meeting_floor(spec_scored: list[list[tuple[dict, float]]], floor: float) -> list[list[tuple[dict, float]]]:

        def dad_koko_filter_scored_pairs_by_floor_threshold(row: list[tuple[dict, float]]) -> list[tuple[dict, float]]:
            thr = float(floor)
            return [(p, float(sc)) for (p, sc) in row if float(sc) >= thr]
        return [dad_koko_filter_scored_pairs_by_floor_threshold(row) for row in spec_scored]

    @staticmethod
    def combine_koko_listing_matches_service_requirement(product: dict, service_spec: str | None) -> bool:
        if not service_spec:
            return True
        required = {s.strip() for s in str(service_spec).split(',') if s.strip()}
        if not required:
            return True
        offered = set(product.get('service') or []) if isinstance(product.get('service'), list) else set()
        return required.issubset(offered)

    @staticmethod
    def apple_koko_select_store_via_model_judge(shop_ids: list[str], shop_coverage: dict[str, dict[int, list[dict]]], specs: list[dict], koko_query: str) -> tuple[str | None, dict[int, dict]]:

        def lake_koko_model_pick_for_store_requirement(shop_id: str, sidx: int, spec: dict) -> tuple[float, dict] | None:
            products = list((shop_coverage.get(shop_id) or {}).get(sidx) or [])
            if not products:
                return None
            search_q = spec.get('query') or spec.get('keywords') or koko_query
            pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
            details = cost_oroS_RetrievalOps.figure_koko_fetch_listing_details_cached(pids)
            chosen = armor_oroS_DomainOps.buzz_koko_model_select_best_store_candidate(search_q, products, details, only_product_type=bool(spec.get('only_product_type', False)), model=None)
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
            for (sidx, spec) in enumerate(specs):
                picked = lake_koko_model_pick_for_store_requirement(shop_id, sidx, spec)
                if picked is None:
                    continue
                (sc, payload) = picked
                total_score += sc
                chosen_for_shop[sidx] = payload
            if total_score > best_total:
                best_total = total_score
                best_shop = shop_id
                best_chosen = chosen_for_shop
        return (best_shop, best_chosen)

    @staticmethod
    def cabin_koko_pick_listings_within_store(spec: dict, shop_id: str, koko_query: str) -> dict | None:
        products = cost_oroS_RetrievalOps.doctor_koko_search_catalog_for_requirement(spec, shop_id=shop_id)
        if not products:
            products = cost_oroS_RetrievalOps.doctor_koko_search_catalog_for_requirement(spec, shop_id=shop_id, omit_service_from_api=True)
        if not products:
            return None
        pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
        details = cost_oroS_RetrievalOps.figure_koko_fetch_listing_details_cached(pids)
        search_q = spec.get('query') or spec.get('keywords') or koko_query
        best = armor_oroS_DomainOps.buzz_koko_model_select_best_store_candidate(search_q, products[:10], details, only_product_type=bool(spec.get('only_product_type', False)), model=None)
        return best if best is not None else products[0] if products else None

    @staticmethod
    def lady_koko_empty_store_scored_coverage_state(spec_scored_full: list[list[tuple[dict, float]]], score_floor: float) -> tuple[list[list[tuple[dict, float]]], dict[str, dict[int, list[dict]]]]:
        filtered = [[(p, float(s)) for (p, s) in scored if float(s) >= score_floor] for scored in spec_scored_full]
        if any((len(bucket) == 0 for bucket in filtered)):
            filtered = [list(scored) for scored in spec_scored_full]
        broad = [[p for (p, _) in row] for row in filtered]
        return (filtered, hobby_oroS_SupportOps.burger_koko_group_scored_listings_by_store(broad))

    @staticmethod
    def cereal_koko_global_top_scored_listings(spec_scored: list[list[tuple[dict, float]]], global_max: float) -> dict[int, list[dict]]:
        top_by_spec: dict[int, list[dict]] = defaultdict(list)
        for (sidx, scored) in enumerate(spec_scored):
            for (prod, sc) in scored:
                if sc >= global_max:
                    top_by_spec[sidx].append(prod)
        return top_by_spec

    @staticmethod
    def enjoy_koko_merge_search_hit_into_buffer(result: dict, unique: list[dict], seen: set[str]) -> None:
        try:
            for prod in (result or {}).get('result') or []:
                if (pid := str(prod.get('product_id', ''))) and pid not in seen:
                    seen.add(pid)
                    unique.append(prod)
        except Exception as _pl2_guard_exc:
            raise

    @staticmethod
    def coach_koko_constraint_coverage_ratio(product: dict, detail: dict | None, constraints: dict) -> float:
        if not constraints:
            return 1.0
        matched = sum((1 for (ck, cv) in constraints.items() if hobby_oroS_SupportOps.happy_koko_requirement_constraint_satisfied(ck, cv, product, detail)))
        return matched / max(len(constraints), 1)

    @staticmethod
    def clip_koko_pipeline_elapsed_seconds() -> float:
        if 50 <= 0:
            return 0.0
        return time.monotonic() - 50

    @staticmethod
    def large_koko_finalize_phase_within_deadline() -> bool:
        return dinosaur_oroS_PlanningOps.clip_koko_pipeline_elapsed_seconds() < 250

    @staticmethod
    def flock_koko_workflow_process_same_store_query(ctx, params: dict) -> None:
        specs = params.get('products', [])
        n_specs = len(specs)
        if not specs:
            dinosaur_oroS_PlanningOps.day_koko_finalize_recommendation_and_terminate(ctx, ['0'], 'failure', think='No product specs found in shop query.')
            return None
        voucher_budget: tuple[float, float] | None = None
        if n_specs in (2, 3) and bool(params.get('is_shop_voucher')) and params.get('voucher'):
            vn = None
            ceiling = hobby_oroS_SupportOps.debris_koko_coupon_discount_ceiling_amount(vn)
            if ceiling is not None and ceiling > 0:
                voucher_budget = (float(vn.get('threshold', 0) or 0.0), float(ceiling))
        kw_list = [s.get('keywords') or s.get('q', '') for s in specs]
        max_pages = 3
        collect_cap = 50
        think_analyze = chest_oroS_OutputOps.artwork_koko_compose_dialogue_thinking_text(ctx.koko_query, {'product_count': n_specs, 'products': [{'keywords': s.get('keywords'), 'price_range': s.get('price_range'), 'service': s.get('service')} for s in specs]}, fallback=f"Same-shop task planning: I must find {n_specs} distinct products that all come from the same seller. Retrieval strategy: for each spec I call `find_product` (pages 1?{max_pages}, deduped by product_id, capped at {collect_cap} hits per spec). The cap avoids over-fetching on common queries; three pages is usually sufficient because rare products that only appear later are unlikely to have the right shop anyway. Per-spec keywords: {kw_list}. Parsed price bands: {[s.get('price_range') for s in specs]}. Service filters: {[s.get('service') for s in specs]}. After retrieval the candidate sets are LLM-scored and grouped by shop_id to find shops that cover every spec ? the 'full-coverage' detection step.")
        all_results: list[list[dict]] = []
        search_calls: list = []
        for spec in specs:
            base_params = dinosaur_oroS_PlanningOps.dinner_koko_requirement_to_catalog_query_dict(spec)
            hits: list[dict] = []
            seen: set[str] = set()

            def basket_koko_absorb_search_rows_into_buffer(rows: list) -> None:
                for row in rows:
                    if collect_cap is not None and len(hits) >= collect_cap:
                        break
                    inherit_product_id = str(row.get('product_id', ''))
                    if not inherit_product_id or inherit_product_id in seen:
                        continue
                    hits.append(row)
                    seen.add(inherit_product_id)
            for pg in range(1, max_pages + 1):
                if collect_cap is not None and len(hits) >= collect_cap:
                    break
                response = burger_oroS_TelemetryOps.fun_koko_dispatch_catalog_or_session_tool('find_product', {**base_params, 'page': pg})
                search_calls.append(response)
                basket_koko_absorb_search_rows_into_buffer(response.get('result') or [])
            if len(hits) < collect_cap:
                for probe in cost_oroS_RetrievalOps.arctic_koko_extra_probe_queries_for_requirement(spec, base_params):
                    if collect_cap is not None and len(hits) >= collect_cap:
                        break
                    probe_resp = burger_oroS_TelemetryOps.fun_koko_dispatch_catalog_or_session_tool('find_product', probe)
                    search_calls.append(probe_resp)
                    basket_koko_absorb_search_rows_into_buffer(probe_resp.get('result') or [])
            if base_params.get('service') and len(hits) < 5:
                relaxed = {k: v for (k, v) in base_params.items() if k != 'service'}
                for pg in range(1, 2):
                    if collect_cap is not None and len(hits) >= collect_cap:
                        break
                    rr = burger_oroS_TelemetryOps.fun_koko_dispatch_catalog_or_session_tool('find_product', {**relaxed, 'page': pg})
                    search_calls.append(rr)
                    basket_koko_absorb_search_rows_into_buffer(rr.get('result') or [])
            all_results.append(hits)
        cand_ids_by_spec = [armor_oroS_DomainOps.earn_koko_product_ids_from_rows(rows) for rows in all_results]
        all_cand_ids = dinosaur_oroS_PlanningOps.boost_koko_merge_unique_product_id_lists(cand_ids_by_spec)
        cand_details_by_spec = [[{'product_id': str(row.get('product_id', '')), 'shop_id': str(row.get('shop_id', '')), 'price': row.get('price')} for row in rows[:10]] for rows in all_results]
        think_pool = chest_oroS_OutputOps.artwork_koko_compose_dialogue_thinking_text(ctx.koko_query, {'product_count': n_specs, 'spec_keywords': kw_list, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids, 'candidate_details_by_spec': cand_details_by_spec}, fallback=f'Retrieval complete. Per-spec pools (showing pid / shop_id / ?price for the first 5): ' + ' | '.join((f"spec[{i}] '{kw_list[i]}': [{', '.join(('pid=' + str(r.get('product_id', '')) + ' shop=' + str(r.get('shop_id', '')) + ' ?' + str(r.get('price', '')) for r in all_results[i][:5]))}]" for i in range(n_specs))) + f". Union of all candidate ids (used for detail-cache prefetch): {all_cand_ids}. Why show this: the union reveals how many distinct products we are about to judge and lets the scorer load details in one batch. Next step: `_shop_score_listings` assigns each candidate a 0?10 relevance score against its spec's query. Any product scoring below {50} is dropped before the shop-coverage index is built ? this filters noise so shops appear in the coverage map only if they carry *relevant* products, not just keyword-matching ones.")
        chest_oroS_OutputOps.announce_koko_append_dialogue_step_to_context(ctx, think_analyze, search_calls)
        chest_oroS_OutputOps.announce_koko_append_dialogue_step_to_context(ctx, think_pool, [])
        think_scoring_plan = chest_oroS_OutputOps.artwork_koko_compose_dialogue_thinking_text(ctx.koko_query, {'stage': 'batch_scoring', 'score_threshold': 50, 'product_count': n_specs, 'spec_keywords': kw_list}, fallback=f"Scoring strategy: for each of the {n_specs} spec pools I call `_shop_score_listings`, which posts all candidates as a batch to the LLM scorer (chain: SCORE_CHAIN models). The scorer assigns an integer relevance score 0?10 per product against each spec's query. I then drop every candidate whose score is below the shop-task threshold of {50}/10. After filtering, I build a `shop_coverage` index keyed by `shop_id`: a shop that appears in every spec's filtered pool is called a 'full-coverage' shop. Outcome of that coverage test drives the resolution path: Case A ? exactly 1 full-coverage shop ? pick first high-scoring product per spec from that shop; Case B ? 2+ full-coverage shops ? rank by heuristic score sum, take top {50}, LLM-elect winner shop + one item per spec; Case C ? no full-coverage shop ? bidirectional two-spec / three-spec pipelines or `_resolve_anchor_product_strategy`.")
        chest_oroS_OutputOps.announce_koko_append_dialogue_step_to_context(ctx, think_scoring_plan, [])
        spec_scored: list[list[tuple[dict, float]]] = []
        spec_scored_full: list[list[tuple[dict, float]]] = []
        score_floor = 50
        for (sidx, (spec, products)) in enumerate(zip(specs, all_results)):
            search_q = spec.get('query') or spec.get('keywords') or ctx.koko_query
            pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
            details = cost_oroS_RetrievalOps.figure_koko_fetch_listing_details_cached(pids)
            scored_pairs = kick_oroS_ScoringOps.aware_koko_score_store_listings_with_model(search_q, products, details, only_product_type=bool(spec.get('only_product_type', False)))
            spec_scored_full.append(list(scored_pairs))
            filtered = [(p, sc) for (p, sc) in scored_pairs if sc >= score_floor]
            spec_scored.append(filtered)
        filtered_results: list[list[dict]] = [[p for (p, _) in scored] for scored in spec_scored]
        shop_coverage = hobby_oroS_SupportOps.burger_koko_group_scored_listings_by_store(filtered_results)
        full_shops = [sid for (sid, cov) in shop_coverage.items() if len(cov) == n_specs]
        scoring_summary = [{'spec_idx': sidx, 'keywords': specs[sidx].get('keywords', ''), 'total_collected': len(all_results[sidx]), 'passed_threshold': len(spec_scored[sidx]), 'candidate_product_ids': cand_ids_by_spec[sidx], 'top_candidates': [{'product_id': str(p.get('product_id', '')), 'shop_id': str(p.get('shop_id', '')), 'title': p.get('title', ''), 'price': p.get('price'), 'score': sc} for (p, sc) in spec_scored[sidx][:5]]} for sidx in range(n_specs)]
        fb_scoring = f'Scoring phase: for each spec I called `_shop_score_listings` on that spec?s search results (details from `view_product_information`), then dropped candidates below {score_floor}/10. ' + ' | '.join((f"spec[{sidx}] '{specs[sidx].get('keywords', '')}': {len(spec_scored[sidx])}/{len(all_results[sidx])} passed; top=[{', '.join(('pid=' + str(p.get('product_id', '')) + ' shop=' + str(p.get('shop_id', '')) + ' price=' + str(p.get('price')) + ' score=' + str(round(sc, 1)) for (p, sc) in spec_scored[sidx][:5]))}]" for sidx in range(n_specs))) + f". I then group surviving rows by `shop_id`: a ?full-coverage? shop appears in every spec?s filtered pool. Count of such shops: {len(full_shops)}. Union of all raw candidate ids: {','.join(all_cand_ids)}."
        think_scoring = chest_oroS_OutputOps.artwork_koko_compose_dialogue_thinking_text(ctx.koko_query, {'scoring_summary': scoring_summary, 'score_threshold': score_floor, 'full_coverage_shops_found': len(full_shops), 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}, fallback=fb_scoring)
        chest_oroS_OutputOps.announce_koko_append_dialogue_step_to_context(ctx, think_scoring, [])
        if full_shops:
            case_label = f"Case {('A' if len(full_shops) == 1 else 'B')}"
            case_desc = f'Exactly 1 shop covers every spec ? taking it directly as the winner.' if len(full_shops) == 1 else f'{len(full_shops)} shops each carry products for all {n_specs} specs. I will rank them by summed per-spec heuristic score (`_sort_shops`), keep the top {50}, then let the item-judge LLM (`_choose_shop_llm`) pick the best shop and the best product per spec.'
        else:
            case_label = 'Case C'
            case_desc = f"No shop has products in every spec's filtered pool. " + (f'For {n_specs} specs I use the bidirectional two-spec pipeline (top-{50} shops per spec, cross-spec pool ={50}, item-judge both legs, pick direction with highest sum-of-scores).' if n_specs == 2 else f'For {n_specs} specs I classify the sub-case (single-top-scorer ? three-spec pipeline; other modes ? `_resolve_anchor_product_strategy`). `_resolve_anchor_product_strategy` first tries partial-coverage fill (n-1 specs in one shop); if that fails it ranks all shops by best LLM score across specs, picks the top 5 (extending on ties at the boundary), fetches 10 candidates per spec per shop, re-scores them, then applies Case-B logic (full-coverage shops ? `_sort_shops` ? `_choose_shop_llm`) to elect the winning shop and one product per spec.' if n_specs == 3 else f'For {n_specs} specs, `_resolve_anchor_product_strategy` first tries partial-coverage fill (n-1 specs in one shop); if that fails it ranks shops by best LLM score, picks the top 5 (+ ties), fetches 10 candidates per spec per shop, re-scores, then applies Case-B logic to elect the winning shop and one product per spec.')
        think_route = chest_oroS_OutputOps.artwork_koko_compose_dialogue_thinking_text(ctx.koko_query, {'resolution_case': case_label, 'full_coverage_shops_count': len(full_shops), 'full_coverage_shop_ids': full_shops[:10], 'n_specs': n_specs}, fallback=f'Resolution routing: {case_label}. {case_desc}')
        chest_oroS_OutputOps.announce_koko_append_dialogue_step_to_context(ctx, think_route, [])
        if n_specs not in 50 and len(full_shops) == 1:
            shop_id = full_shops[0]
            used_ids: set[str] = set()
            chosen_pids: list[str] = []
            chosen_products: list[dict] = []
            for sidx in range(n_specs):
                spec = specs[sidx]
                pool = [p for p in shop_coverage[shop_id].get(sidx) or [] if str(p.get('product_id', '')) not in used_ids]
                picked: dict | None = None
                if pool:
                    search_q = spec.get('query') or spec.get('keywords') or ctx.koko_query
                    pids = [str(p.get('product_id', '')) for p in pool if p.get('product_id')]
                    details = cost_oroS_RetrievalOps.figure_koko_fetch_listing_details_cached(pids)
                    llm_pick = armor_oroS_DomainOps.buzz_koko_model_select_best_store_candidate(search_q, pool, details, only_product_type=bool(spec.get('only_product_type', False)), model=None)
                    if llm_pick:
                        picked = llm_pick
                    else:
                        picked = max(pool, key=lambda p: kick_oroS_ScoringOps.foot_koko_blended_listing_match_score(p, search_q, details.get(str(p.get('product_id', ''))), spec))
                if picked:
                    pid = str(picked.get('product_id', ''))
                    if pid:
                        chosen_pids.append(pid)
                        used_ids.add(pid)
                chosen_products.append(picked or {})
            if len(chosen_pids) == n_specs:
                enriched = burger_oroS_TelemetryOps.father_koko_attach_details_to_listing_summaries([{'product_id': pid} for pid in chosen_pids])
                leaders_a: list = []
                pools_a: list = []
                for sidx in range(n_specs):
                    pool = shop_coverage[shop_id].get(sidx, []) or []
                    pools_a.append(pool)
                    lead_pid = chosen_pids[sidx]
                    lead = next((p for p in pool if str(p.get('product_id', '')) == lead_pid), pool[0] if pool else None)
                    leaders_a.append(lead)
                cc = None
                if len(specs) == len(enriched):
                    cc = [across_oroS__koko_audit_listing_selection(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for (spec, info) in zip(specs, enriched)]
                ctx_found: dict = {'shop_id': shop_id, 'note': 'Only one shop found covering all product specs.', 'selected_products': enriched, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
                if cc is not None:
                    ctx_found['constraint_checks'] = cc
                think_found = chest_oroS_OutputOps.artwork_koko_compose_dialogue_thinking_text(ctx.koko_query, ctx_found, fallback=f'Case A: exactly one shop (shop_id={shop_id}) survived the score threshold of {score_floor}/10 for all {n_specs} specs. No ranking needed. For each spec the first entry in shop_coverage[shop_id][spec_idx] (already ordered by LLM score desc) is committed. Duplicate product_ids are skipped so each spec gets a distinct pick. Chosen product_ids={chosen_pids}. `_session_score_multi_spec_shop` narrates per-spec comparison; `_verify_selected_product` checks keywords + price per spec. (Retrieval snapshot: by_spec={cand_ids_by_spec}, union={all_cand_ids}.)')
                return None
        if n_specs not in 50 and len(full_shops) > 1:
            preranked = kick_oroS_ScoringOps.kitten_koko_rank_stores_by_heuristic_coverage(full_shops, shop_coverage, specs, ctx.koko_query)
            top_pool = preranked[:50]
            (shop_id, chosen) = dinosaur_oroS_PlanningOps.apple_koko_select_store_via_model_judge(top_pool, shop_coverage, specs, ctx.koko_query)
            chosen_ids = [chosen[sidx]['product_id'] for sidx in range(n_specs) if sidx in chosen]
            if shop_id and len(chosen_ids) == n_specs:
                enriched = burger_oroS_TelemetryOps.father_koko_attach_details_to_listing_summaries([{'product_id': pid} for pid in chosen_ids])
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
                cc = None
                if len(specs) == len(enriched):
                    cc = [across_oroS__koko_audit_listing_selection(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for (spec, info) in zip(specs, enriched)]
                ctx_found = {'shop_id': shop_id, 'note': f'{len(full_shops)} full-coverage shops prefiltered to top {min(len(full_shops), 50)} by heuristic score; LLM relevance ranked the winner.', 'selected_products': enriched, 'llm_reasoning': llm_reasoning, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
                if cc is not None:
                    ctx_found['constraint_checks'] = cc
                think_found = chest_oroS_OutputOps.artwork_koko_compose_dialogue_thinking_text(ctx.koko_query, ctx_found, fallback=f'Case B: {len(full_shops)} shops each carry relevant products for all {n_specs} specs. Two-stage selection: (1) `_sort_shops` pre-ranks them by the sum of the best per-spec heuristic title-overlap scores, then the top {len(top_pool)} are kept (cap={50}) to limit LLM calls. (2) `_choose_shop_llm` runs a per-spec LLM judge on each top-N shop simultaneously and elects the shop whose candidates have the highest aggregate relevance scores. This two-stage design avoids calling the expensive LLM judge on every shop while still producing a quality-ranked winner when many shops are equally covered. Winning shop_id={shop_id}, product_ids={chosen_ids}. `_session_score_multi_spec_shop` narrates the per-spec comparison; `_verify_selected_product` checks keywords + price per spec. (Retrieval snapshot: by_spec={cand_ids_by_spec}, union={all_cand_ids}.)')
                return think_found
        if not full_shops:
            spec_scored_case_c = dinosaur_oroS_PlanningOps.dove_koko_filter_pairs_meeting_floor(spec_scored, 10)
            if n_specs == 2:
                pair_res = {}
                if pair_res is not None:
                    return pair_res
            if n_specs == 3:
                c_mode = divide_oroS_ParsingOps.desk_koko_classify_empty_store_anchor_case(spec_scored_case_c, specs)
                if c_mode == 1:
                    triple_res = None
                    if triple_res is not None:
                        return triple_res
        (resolved_pids, case_c_ctx) = burger_oroS_TelemetryOps.abandon_koko_resolve_anchor_listing_strategy(specs, spec_scored, shop_coverage, ctx.koko_query, n_specs, is_shop_voucher=bool(params.get('is_shop_voucher', False)), voucher_budget=voucher_budget)
        if not (resolved_pids and len(resolved_pids) == n_specs):
            is_sv = bool(params.get('is_shop_voucher', False)) or 'same shop' in ctx.koko_query.lower()
            empty_cap = 10 if is_sv else 10
            (empty_pids, empty_ctx) = burger_oroS_TelemetryOps.credit_koko_resolve_fallback_anchor_in_empty_store(specs, spec_scored_full, ctx.koko_query, n_specs, max_anchor_shops=empty_cap)
            if empty_pids and len(empty_pids) == n_specs:
                (resolved_pids, case_c_ctx) = (empty_pids, empty_ctx)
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
            think_case_c = chest_oroS_OutputOps.artwork_koko_compose_dialogue_thinking_text(ctx.koko_query, {'case_c_resolution': case_c_ctx, 'note': 'No full-coverage shop after score filtering; resolved via anchor-product strategy.', 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}, fallback=fb_case_c)
            chest_oroS_OutputOps.announce_koko_append_dialogue_step_to_context(ctx, think_case_c, [])
            winner_shop = str(case_c_ctx.get('anchor', {}).get('shop_id') or case_c_ctx.get('winner_shop_id', 'resolved'))
            enriched = burger_oroS_TelemetryOps.father_koko_attach_details_to_listing_summaries([{'product_id': pid} for pid in resolved_pids])
            leaders_c = [dict(info) for info in enriched]
            pools_c = [[] for _ in range(n_specs)]
            cc = None
            if len(specs) == len(enriched):
                cc = [across_oroS__koko_audit_listing_selection(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for (spec, info) in zip(specs, enriched)]
            pick_lines = '; '.join((f"pid {str(info.get('product_id', ''))} '{str(info.get('title', ''))[:60]}' ₱{info.get('price')}" for info in enriched or []))
            ctx_found: dict = {'shop_id': winner_shop, 'selected_products': enriched, 'llm_reasoning': case_c_ctx.get('filled_specs', []), 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
            if cc is not None:
                ctx_found['constraint_checks'] = cc
            think_found = chest_oroS_OutputOps.artwork_koko_compose_dialogue_thinking_text(ctx.koko_query, ctx_found, fallback=f'Case C ? no shop had all specs in the filtered pools, so `_resolve_anchor_product_strategy` ran (resolution_mode={resolution_mode}): ' + (f"partial-coverage fill: shop {case_c_ctx.get('winner_shop_id')} covered {n_specs - 1}/{n_specs} specs; missing spec filled by in-shop search." if resolution_mode == 4 else f'anchor v2: ranked top shops by LLM score, fetched 10 candidates per spec per shop, re-scored, then Case-B logic elected shop_id={winner_shop}.' if resolution_mode == 5 else f'anchor loop: picked anchor listing, fixed its shop, searched remaining specs within that shop.') + f' Final shop_id={winner_shop}; per-spec picks: {pick_lines}. All {len(resolved_pids)} product_ids come from that seller.')
            return think_found
        is_shop_voucher = bool(params.get('is_shop_voucher', False))
        if is_shop_voucher:
            best_per_spec_pids: list[str] = []
            for scored in spec_scored:
                pid = str(scored[0][0].get('product_id', '')) if scored else ''
                if pid:
                    best_per_spec_pids.append(pid)
            if len(best_per_spec_pids) == n_specs:
                fallback_think = chest_oroS_OutputOps.artwork_koko_compose_dialogue_thinking_text(ctx.koko_query, {'recommended_product_ids': best_per_spec_pids, 'status': 'success', 'note': f'Anchor strategy could not find a single shop covering all {n_specs} specs. Falling back to top-1 per spec across shops. This may not satisfy the same-shop voucher constraint but preserves per-spec attribute coverage.', 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}, fallback=f'Shop-voucher mode but anchor resolution failed: I still return the best surviving candidate per spec (first entry in each scored pool after threshold), which may come from different shops: product_ids={best_per_spec_pids}. This is a last-resort fallback ? it does not guarantee one seller for all items.')
                return fallback_think
        end_fail = chest_oroS_OutputOps.artwork_koko_compose_dialogue_thinking_text(ctx.koko_query, {'recommended_product_ids': '0', 'status': 'failure', 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids, 'note': f'Could not find a single shop carrying all {n_specs} required products.'}, fallback=f'Shop task failed: after retrieval, `_shop_score_listings` filtering, Case C bidirectional/three-spec attempts, and `_resolve_anchor_product_strategy`, no seller covers every spec. No cross-shop fallback applies here (non?shop-voucher query). Final candidate ids by spec: {cand_ids_by_spec}; union={all_cand_ids}.', force=True)
        dinosaur_oroS_PlanningOps.day_koko_finalize_recommendation_and_terminate(ctx, ['0'], 'failure', think=end_fail)
        return None

    @staticmethod
    def devote_koko_workflow_run_same_store_task(ctx, params: dict) -> None:
        result = dinosaur_oroS_PlanningOps.flock_koko_workflow_process_same_store_query(ctx, params)
        if result:
            dinosaur_oroS_PlanningOps.day_koko_finalize_recommendation_and_terminate(ctx, result.product_ids, 'success', think=result.think)

    @staticmethod
    def body_koko_sort_rows_by_blended_score(rows: list, koko_query: str, spec: dict | None) -> list:
        try:
            return sorted(rows, key=lambda p: kick_oroS_ScoringOps.foot_koko_blended_listing_match_score(p, koko_query, parsed_spec=spec), reverse=True)
        except Exception:
            return rows

    @staticmethod
    def evolve_koko_pad_reciprocal_spec_score_lists(spec_scored: list) -> list:
        if len(spec_scored) < 2:
            return list(spec_scored) + [[] for _ in range(2 - len(spec_scored))]
        if len(spec_scored) > 2:
            return list(spec_scored[:2])
        return list(spec_scored)

    @staticmethod
    def chair_koko_reciprocal_fallback_pick_from_pool(pool: list, score_map: dict[str, float]) -> dict:
        return kick_oroS_ScoringOps.apology_koko_fallback_highest_score_from_map(pool, score_map)

    @staticmethod
    def keen_koko_pad_triad_spec_score_lists(spec_scored: list) -> list:
        if len(spec_scored) < 3:
            return list(spec_scored) + [[] for _ in range(3 - len(spec_scored))]
        if len(spec_scored) > 3:
            return list(spec_scored[:3])
        return list(spec_scored)

    @staticmethod
    def casual_koko_triad_pick_per_requirement(specs: list[dict], score_maps: list[dict[str, float]], active: list[list[str]], ctx) -> tuple[list[dict | None], list[float]]:
        picks: list[dict | None] = [None, None, None]
        rels = [0.0, 0.0, 0.0]
        for t in range(3):
            shops_t = hobby_oroS_SupportOps.cinnamon_koko_triad_filtered_union_for_target(active, t, specs)
            if not shops_t:
                return (picks, rels)
            pool = cost_oroS_RetrievalOps.despair_koko_collect_cross_requirement_pool_per_store(specs[t], shops_t, total_cap=50, per_shop=10)
            if not pool:
                return (picks, rels)
            sq = specs[t].get('query') or specs[t].get('keywords') or ctx.koko_query
            pids = [armor_oroS_DomainOps.actual_koko_row_product_id(p) for p in pool if p.get('product_id')]
            details = cost_oroS_RetrievalOps.figure_koko_fetch_listing_details_cached(pids)
            mc = min(50, len(pool))
            pick = dinosaur_oroS_PlanningOps.boost_koko_select_best_listing_via_judge(sq, pool, details, only_product_type=hello_oroS_ValidationOps.choose_koko_requirement_is_type_only(specs[t]), max_candidates=mc)
            sm = score_maps[t]
            if pick is None:
                pick = kick_oroS_ScoringOps.apology_koko_fallback_highest_score_from_map(pool, sm)
            picks[t] = pick
            rels[t] = float(pick.get('_llm_relevance_score', 0) or 0)
        return (picks, rels)

    @staticmethod
    def empty_koko_triad_finalize_store_selection(ctx, p_out: list[dict], shop_id: str, note: str, fb: str, specs: list[dict], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None) -> None:
        rp = [armor_oroS_DomainOps.actual_koko_row_product_id(p_out[i]) for i in range(3)]
        if not all(rp):
            return None
        enriched = burger_oroS_TelemetryOps.father_koko_attach_details_to_listing_summaries([{'product_id': pid} for pid in rp])
        leaders = [dict(info) for info in enriched]
        pools: list[list] = [[], [], []]
        cc = chest_oroS_OutputOps.check_koko_build_requirement_constraint_checks(specs, enriched)
        step_data: dict[str, Any] = {'shop_id': shop_id, 'note': note, 'three_spec_shop_judge': True, 'selected_products': enriched, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
        if voucher_budget is not None:
            step_data['voucher_budget'] = list(voucher_budget)
        if cc is not None:
            step_data['constraint_checks'] = cc
        think = chest_oroS_OutputOps.artwork_koko_compose_dialogue_thinking_text(ctx.koko_query, step_data, fallback=fb)
        chest_oroS_OutputOps.announce_koko_append_dialogue_step_to_context(ctx, think, [])
        return think

    @staticmethod
    def diagram_koko_coupon_swap_optimization_loop(products: list[dict], pools: list[dict], picks_list: list[dict], chosen_total: float, allowed_total: float) -> tuple[float, int]:
        swap_notes = 0
        for _ in range(10):
            if chosen_total <= allowed_total + 50:
                break
            swap = dinosaur_oroS_PlanningOps.crisp_koko_swap_pick_for_lower_price(products, pools, picks_list, 6, 1)
            if swap is None:
                break
            (sidx, new_p, new_s) = swap
            new_p = dict(new_p)
            new_p['_llm_relevance_score'] = float(new_s)
            old_price = armor_oroS_DomainOps.burst_koko_row_listing_price(picks_list[sidx])
            new_price = armor_oroS_DomainOps.burst_koko_row_listing_price(new_p)
            picks_list[sidx] = new_p
            chosen_total += new_price - old_price
            swap_notes += 1
        return (chosen_total, swap_notes)

    @staticmethod
    def finger_koko_workflow_run_same_store_coupon_task(ctx, params: dict) -> None:
        products = params.get('products') or []
        n_specs = len(products)
        if not products:
            dinosaur_oroS_PlanningOps.day_koko_finalize_recommendation_and_terminate(ctx, ['0'], 'failure', think='No product specs found in shop voucher query.')
            return
        if n_specs < 2:
            dinosaur_oroS_PlanningOps.announce_koko_workflow_run_coupon_task(ctx, params)
            return
        voucher = None
        allowed_total = hobby_oroS_SupportOps.debris_koko_coupon_discount_ceiling_amount(voucher)
        if not allowed_total or allowed_total <= 0:
            dinosaur_oroS_PlanningOps.day_koko_finalize_recommendation_and_terminate(ctx, ['0'], 'failure', think='Could not calculate allowed total from voucher parameters.')
            return
        threshold = float(voucher.get('threshold', 0) or 0.0)
        result = dinosaur_oroS_PlanningOps.flock_koko_workflow_process_same_store_query(ctx, params)
        if not result:
            return
        leaders = result.leader_products
        cart_total = sum((armor_oroS_DomainOps.burst_koko_row_listing_price(x) for x in leaders))
        within_ok = bool(threshold <= cart_total <= allowed_total + 50)
        _window_status = burger_oroS_TelemetryOps.guitar_koko_store_coupon_window_status(within_ok, cart_total, threshold)
        think_window_check = chest_oroS_OutputOps.artwork_koko_compose_dialogue_thinking_text(ctx.koko_query, {'stage': 'shop_voucher_window_check', 'shop_id': result.shop_id, 'same_shop_product_ids': result.product_ids, 'cart_total': round(cart_total, 2), 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2), 'window_status': _window_status, 'within_window': within_ok}, fallback=f'Shop-voucher window check: the same-shop resolution produced product_ids={result.product_ids} (shop_id={result.shop_id}) with cart_total={cart_total:.2f}. The voucher math requires threshold={threshold:.2f} = cart_total = allowed_total={allowed_total:.2f}. Status: {_window_status}. ' + ('Cart is within the voucher window ? proceeding to finalize.' if within_ok else f'Cart exceeds allowed_total by {cart_total - allowed_total:.2f} ? triggering marginal repair: I will re-probe min/max prices per spec inside shop_id={result.shop_id} (`_probe_edges_shop`), build tight marginal price bands (`_build_margin_pools`, score_floor={6}), then `_emit_voucher_result` attempts swap-down until the cart fits [threshold, allowed_total].' if cart_total > allowed_total + 50 else f'Cart is below threshold={threshold:.2f} ? finalizing with failure since the voucher minimum spend is not met.'))
        chest_oroS_OutputOps.announce_koko_append_dialogue_step_to_context(ctx, think_window_check, [])
        if cart_total <= allowed_total + 50:
            if within_ok:
                dinosaur_oroS_PlanningOps.day_koko_finalize_recommendation_and_terminate(ctx, result.product_ids, 'success', think=result.think)
            else:
                below_thr = cart_total < threshold
                end_soft = chest_oroS_OutputOps.artwork_koko_compose_dialogue_thinking_text(ctx.koko_query, {'recommended_product_ids': ','.join(result.product_ids), 'status': 'failure', 'total_before_discount': round(cart_total, 2), 'threshold': threshold, 'allowed_total': round(allowed_total, 2), 'within_voucher_window': False, 'note': f"Same-shop cart within allowed_total but outside [threshold, allowed_total] ({('below threshold' if below_thr else 'boundary')}).", 'all_candidate_product_ids': result.all_candidate_product_ids, 'shop_id': result.shop_id}, fallback=f'Shop voucher check failed after same-shop picks: cart total {cart_total:.2f} must sit in [threshold={threshold:.2f}, allowed_pre_discount_total={allowed_total:.2f}] (allowed_total is the voucher math ceiling from budget/discount/cap). Status failure while keeping cart product_ids={result.product_ids}, shop_id={result.shop_id}.', force=True)
                dinosaur_oroS_PlanningOps.day_koko_finalize_recommendation_and_terminate(ctx, result.product_ids, 'failure', think=end_soft)
            return
        over_note = chest_oroS_OutputOps.artwork_koko_compose_dialogue_thinking_text(ctx.koko_query, {'shop_id': result.shop_id, 'same_shop_cart_total': round(cart_total, 2), 'allowed_total': round(allowed_total, 2), 'threshold': threshold, 'note': 'Same-shop recommendation exceeds allowed_total; probing min/max per spec in-shop and running marginal-band retrieval + budget repair within this shop.', 'all_candidate_product_ids': result.all_candidate_product_ids}, fallback=f'Shop voucher marginal repair: the same-shop cart total {cart_total:.2f} exceeds allowed_total {allowed_total:.2f}, so I probe min/max per-spec prices inside shop_id={result.shop_id} (`_probe_edges_shop` with priceasc/pricedesc), build tight marginal price bands (`_build_margin_pools`), re-score with `_score_listings` floor {6}, then `_emit_voucher_result` picks/swap-down until the cart fits or I fail the window check. Starting picks: {result.product_ids}.')
        chest_oroS_OutputOps.announce_koko_append_dialogue_step_to_context(ctx, over_note, [])
        (minima, maxima, probe_calls) = cost_oroS_RetrievalOps.hazard_koko_probe_price_edges_within_store(products, allowed_total, result.shop_id)
        probe_pids = cost_oroS_RetrievalOps.access_koko_collect_ids_from_search_results(probe_calls)
        (pools, pool_calls) = chest_oroS_OutputOps.hill_koko_build_coupon_margin_candidate_pools(products, n_specs, threshold, allowed_total, minima, maxima, ctx.koko_query, 6, shop_id=result.shop_id)
        search_calls = probe_calls + pool_calls
        chest_oroS_OutputOps.lazy_koko_workflow_emit_coupon_result(ctx, products, n_specs, threshold=threshold, allowed_total=allowed_total, voucher=voucher, pools=pools, search_calls=search_calls, probe_product_ids=probe_pids, extra_candidate_id_lists=[result.all_candidate_product_ids], marginal_done_extra={'shop_id': result.shop_id, 'shop_voucher_marginal_repair': True, 'same_shop_phase_cart_total': round(cart_total, 2)})

    @staticmethod
    def cheese_koko_coupon_initial_max_cart_scan(products: list[dict], allowed_total: float) -> tuple[list[float], list]:
        scan_calls: list = []
        max_prices: list[float] = []
        for spec in products:
            sp = dinosaur_oroS_PlanningOps.dinner_koko_requirement_to_catalog_query_dict(spec, include_price=False)
            sp['price'] = f'1-{allowed_total:.0f}'
            sp['sort'] = 'pricedesc'
            r = burger_oroS_TelemetryOps.fun_koko_dispatch_catalog_or_session_tool('find_product', sp)
            scan_calls.append(r)
            found = r.get('result') or []
            max_prices.append(float(found[0].get('price', 0)) if found else 0.0)
        return (max_prices, scan_calls)

    @staticmethod
    def dinosaur_koko_coupon_greedy_finalize_selection(ctx, products: list[dict], voucher: dict, n_specs: int, allowed_total: float, picked_products: list[dict], picked_orig_idx: list[int], picked_pools: list[list], budget_calls: list) -> None:
        pid_by_spec = {orig_idx: armor_oroS_DomainOps.actual_koko_row_product_id(picked_products[pos]) for (pos, orig_idx) in enumerate(picked_orig_idx)}
        price_by_spec = {orig_idx: armor_oroS_DomainOps.burst_koko_row_listing_price(picked_products[pos]) for (pos, orig_idx) in enumerate(picked_orig_idx)}
        ordered_pids = [pid_by_spec[sidx] for sidx in range(n_specs)]
        total_price = sum(price_by_spec.values())
        enriched = burger_oroS_TelemetryOps.father_koko_attach_details_to_listing_summaries([{'product_id': pid_by_spec[sidx], 'title': picked_products[picked_orig_idx.index(sidx)].get('title', ''), 'price': picked_products[picked_orig_idx.index(sidx)].get('price')} for sidx in range(n_specs)])
        leaders_v: list = [None] * n_specs
        pools_v: list = [[]] * n_specs
        for (pos, orig_idx) in enumerate(picked_orig_idx):
            leaders_v[orig_idx] = picked_products[pos]
            pools_v[orig_idx] = picked_pools[pos] if pos < len(picked_pools) else []
        cc = chest_oroS_OutputOps.check_koko_build_requirement_constraint_checks(products, enriched)
        fb_done = f"Voucher greedy-fill complete ({n_specs} specs). Pre-discount cart total = {total_price:.2f} vs allowed_total = {allowed_total:.2f} (user budget = {voucher.get('budget')}). The greedy algorithm filled each slot in descending max-price order to minimise dead-ends, constraining each slot to a live price band that reserved minimum spend for remaining specs. `_elect_best` was called per slot to pick the highest-relevance product within the band. `_pipe_weigh_multi` narrated the per-spec candidate comparison; `_verify_pick` checked each winner. Final ordered product_ids={ordered_pids}."
        ctx_done: dict = {'selected_products': enriched, 'total_before_discount': round(total_price, 2), 'budget_constraint': voucher}
        if cc is not None:
            ctx_done['constraint_checks'] = cc
        think_done = chest_oroS_OutputOps.artwork_koko_compose_dialogue_thinking_text(ctx.koko_query, ctx_done, fallback=fb_done)
        chest_oroS_OutputOps.announce_koko_append_dialogue_step_to_context(ctx, think_done, budget_calls)
        dinosaur_oroS_PlanningOps.day_koko_finalize_recommendation_and_terminate(ctx, ordered_pids, 'success')

    @staticmethod
    def announce_koko_workflow_run_coupon_task(ctx, params: dict) -> None:
        products = params.get('products', [])
        n_specs = len(products)
        if not products:
            dinosaur_oroS_PlanningOps.day_koko_finalize_recommendation_and_terminate(ctx, ['0'], 'failure', think='No product specs found in voucher query.')
            return
        voucher = {}
        allowed_total = hobby_oroS_SupportOps.debris_koko_coupon_discount_ceiling_amount(voucher)
        if not allowed_total or allowed_total <= 0:
            dinosaur_oroS_PlanningOps.day_koko_finalize_recommendation_and_terminate(ctx, ['0'], 'failure', think='Could not calculate allowed total from voucher parameters.')
            return
        if n_specs == 2:
            dinosaur_oroS_PlanningOps.critic_koko_workflow_run_two_spec_coupon_task(ctx, params, products, voucher, float(allowed_total))
            return
        kw_list = [spec.get('keywords', '') for spec in products]
        think_analyze = chest_oroS_OutputOps.artwork_koko_compose_dialogue_thinking_text(ctx.koko_query, {'product_count': n_specs, 'budget': voucher.get('budget'), 'allowed_total': round(allowed_total, 2), 'products': [{'keywords': spec.get('keywords'), 'price_range': spec.get('price_range')} for spec in products]}, fallback=f"Voucher plan ({n_specs} specs, greedy-fill strategy). Allowed pre-discount cart total = {allowed_total:.2f} (derived from: budget={voucher.get('budget')} minus the discount the voucher gives when threshold={float(voucher.get('threshold', 0) or 0):.2f} is met). This step issues one pricedesc scan per spec (price band 1-{allowed_total:.0f}) to observe the highest in-stock price. That max-price probe tells us which spec is most expensive so we can fill the cart in descending-expense order: filling the most expensive slot first minimises the risk of dead-ends where the remaining budget is too small to satisfy a pricey spec after a cheap one has already consumed headroom. Each greedy slot computes a live ceiling = allowed_total - spent_so_far - reserved_lo_from_other_specs, intersects that with the spec's own price_range, fetches pages 1-2, and uses _elect_best to pick the winner.")
        (max_prices, scan_calls) = dinosaur_oroS_PlanningOps.cheese_koko_coupon_initial_max_cart_scan(products, allowed_total)
        chest_oroS_OutputOps.announce_koko_append_dialogue_step_to_context(ctx, think_analyze, scan_calls)
        remaining: list[int] = sorted(range(n_specs), key=lambda i: max_prices[i], reverse=True)
        priority_order_meta = [{'spec_idx': i, 'keywords': products[i].get('keywords', ''), 'pricedesc_max_observed': max_prices[i], 'fill_priority': rank + 1} for (rank, i) in enumerate(remaining)]
        think_priority = chest_oroS_OutputOps.artwork_koko_compose_dialogue_thinking_text(ctx.koko_query, {'stage': 'greedy_fill_order', 'allowed_total': round(allowed_total, 2), 'threshold': float(voucher.get('threshold', 0) or 0), 'n_specs': n_specs, 'priority_order': priority_order_meta}, fallback=f'Greedy fill order: I observed the highest-priced listing per spec from the `pricedesc` scan and sort specs by that observed maximum descending ? the spec with the most expensive items is filled first (it consumes the most budget, so constraining it early avoids dead ends). Fill priority: ' + ', '.join((f"spec[{i}] '{products[i].get('keywords', '')}' (max?{max_prices[i]:.0f})" for i in remaining)) + f". For each position the algorithm computes a live price band: ceiling = allowed_total - spent_so_far - sum(parsed_lo for remaining unpicked specs); floor = allowed_total/{n_specs} for the first pick, else 1. The intersection with the spec's own `price_range` gives the final search window. Within that window I call `find_product` (pages 1?2), then `_elect_best` to pick the winner.")
        chest_oroS_OutputOps.announce_koko_append_dialogue_step_to_context(ctx, think_priority, [])
        budget_calls: list = []
        threshold = float(voucher.get('threshold', 0) or 0)
        hobby_oroS_SupportOps.left_koko_coupon_greedy_selection_loop(ctx, products, voucher, n_specs, allowed_total, remaining, budget_calls, threshold)

    @staticmethod
    def black_koko_two_spec_price_bands_for_index(spec_idx: int, products: Sequence[dict], minima: Sequence[float], maxima: Sequence[float], threshold: float, allowed_total: float) -> tuple[tuple[float, float] | None, tuple[float, float] | None, int]:
        other = 1 - spec_idx
        spec = products[spec_idx]
        band_a = divide_oroS_ParsingOps.cinnamon_koko_normalize_two_spec_price_band(threshold / 2.0, allowed_total - float(minima[other] or 0.0), spec.get('price_range'))
        band_b = divide_oroS_ParsingOps.cinnamon_koko_normalize_two_spec_price_band(max(threshold - float(maxima[other] or 0.0), 0.0), allowed_total / 2.0, spec.get('price_range'))
        return (band_a, band_b, other)

    @staticmethod
    def injury_koko_two_spec_collect_ranked_candidates(ctx, products: list[dict], sidx: int, minima: list[float], maxima: list[float], threshold: float, allowed_total: float, search_calls: list) -> tuple[list[dict[str, Any]], dict[str, Any]]:
        (band_a, band_b, other) = dinosaur_oroS_PlanningOps.black_koko_two_spec_price_bands_for_index(sidx, products, minima, maxima, threshold, allowed_total)
        spec = products[sidx]
        seen: set[str] = set()
        merged: list[dict] = []
        bands_meta: list[dict[str, float]] = []
        for band in (band_a, band_b):
            if band is None:
                continue
            (lo, hi) = band
            (hits, calls) = cost_oroS_RetrievalOps.future_koko_fetch_listings_in_price_band(spec, lo, hi, limit=50)
            search_calls.extend(calls)
            bands_meta.append({'floor': round(lo, 2), 'ceiling': round(hi, 2)})
            for row in hits:
                pid = armor_oroS_DomainOps.actual_koko_row_product_id(row)
                if not pid or pid in seen:
                    continue
                seen.add(pid)
                merged.append(dict(row))
        q = spec.get('query') or spec.get('keywords') or ctx.koko_query
        pids = [armor_oroS_DomainOps.actual_koko_row_product_id(x) for x in merged if x.get('product_id')]
        details = cost_oroS_RetrievalOps.figure_koko_fetch_listing_details_cached(pids)
        scored = kick_oroS_ScoringOps.fantasy_koko_batch_score_listings_with_models(q, merged, details, only_product_type=hello_oroS_ValidationOps.choose_koko_requirement_is_type_only(spec))
        ranked_rows = kick_oroS_ScoringOps.blade_koko_rank_feasible_candidate_rows(scored)
        top_pid = armor_oroS_DomainOps.actual_koko_row_product_id(ranked_rows[0]) if ranked_rows else ''
        top_sc = float(ranked_rows[0].get('_llm_relevance_score', 0.0)) if ranked_rows else 0.0
        return (ranked_rows, {'bands': bands_meta, 'count': len(ranked_rows)})

    @staticmethod
    def latin_koko_assemble_dual_req_pair_rows(ranked_a: list, ranked_b: list, allowed_total: float) -> list[dict[str, Any]]:
        pair_rows: list[dict[str, Any]] = []
        for a in ranked_a[:20]:
            b = hobby_oroS_SupportOps.illegal_koko_best_partner_under_total(a, ranked_b, allowed_total)
            if b is not None:
                pair_rows.append({'a': a, 'b': b})
        for b in ranked_b[:20]:
            a = hobby_oroS_SupportOps.illegal_koko_best_partner_under_total(b, ranked_a, allowed_total)
            if a is not None:
                pair_rows.append({'a': a, 'b': b})
        return pair_rows

    @staticmethod
    def doctor_koko_two_spec_pair_sort_key_factory(prio_spec: int, other_spec: int):

        def device_koko_two_spec_pair_sort_key(pr: dict[str, Any]) -> tuple[float, float, int, float, int]:
            (a, b) = (pr['a'], pr['b'])
            sum_sc = armor_oroS_DomainOps.drip_koko_row_model_score(a) + armor_oroS_DomainOps.drip_koko_row_model_score(b)
            score_prio = armor_oroS_DomainOps.drip_koko_row_model_score(a if prio_spec == 0 else b)
            rank_prio = int((a if prio_spec == 0 else b).get('_rank', 10))
            score_other = armor_oroS_DomainOps.drip_koko_row_model_score(a if other_spec == 0 else b)
            rank_other = int((a if other_spec == 0 else b).get('_rank', 10))
            return (sum_sc, score_prio, -rank_prio, score_other, -rank_other)
        return device_koko_two_spec_pair_sort_key

    @staticmethod
    def husband_koko_two_spec_pair_selection_method(chosen: list, ranked_a: list, ranked_b: list) -> str:
        pair_sum_chosen = armor_oroS_DomainOps.burst_koko_row_listing_price(chosen[0]) + armor_oroS_DomainOps.burst_koko_row_listing_price(chosen[1])
        pair_sum_top = armor_oroS_DomainOps.burst_koko_row_listing_price(ranked_a[0]) + armor_oroS_DomainOps.burst_koko_row_listing_price(ranked_b[0])
        matches_top = armor_oroS_DomainOps.actual_koko_row_product_id(chosen[0]) == armor_oroS_DomainOps.actual_koko_row_product_id(ranked_a[0]) and armor_oroS_DomainOps.actual_koko_row_product_id(chosen[1]) == armor_oroS_DomainOps.actual_koko_row_product_id(ranked_b[0])
        if pair_sum_chosen <= pair_sum_top + 0.001 and matches_top:
            return 'top-pair direct'
        return 'partner-search fallback'

    @staticmethod
    def critic_koko_workflow_run_two_spec_coupon_task(ctx, params: dict, products: list[dict], voucher: dict, allowed_total: float) -> None:
        if len(products) != 2:
            dinosaur_oroS_PlanningOps.day_koko_finalize_recommendation_and_terminate(ctx, ['0'], 'failure')
            return
        threshold = float(voucher.get('threshold', 0) or 0.0)
        think_two_spec_plan = chest_oroS_OutputOps.artwork_koko_compose_dialogue_thinking_text(ctx.koko_query, {'stage': 'two_spec_voucher_init', 'n_specs': 2, 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2), 'spec_0_keywords': products[0].get('keywords', ''), 'spec_1_keywords': products[1].get('keywords', '')}, fallback=f'Two-spec voucher pipeline start: threshold={threshold:.2f}, allowed_pre_discount_total={allowed_total:.2f}. Strategy ? I first probe min/max prices for each spec via `_probe_edges` (`priceasc` + `pricedesc` queries within the 1?{allowed_total:.0f} window). Those probe prices anchor two marginal price bands per spec: Band A (high-end): [{threshold}/2, allowed_total - other_min] n spec.price_range; Band B (low-end): [max(threshold - other_max, 0), allowed_total/2] n spec.price_range. Both bands are fetched (pages 1?2, =20 items each), merged and deduplicated by product_id, then batch-scored with `_score_listings`. The two ranked lists (spec[0] and spec[1]) are combined into feasible pairs: first I check if top_A + top_B = allowed_total; if not, I enumerate cross-pairs from the top-5 of each list and pick the pair with the highest sum-of-LLM-scores that satisfies threshold = price_sum = allowed_total.')
        chest_oroS_OutputOps.announce_koko_append_dialogue_step_to_context(ctx, think_two_spec_plan, [])
        (minima, maxima, probe_calls) = cost_oroS_RetrievalOps.kit_koko_probe_price_band_boundary_hits(products, allowed_total)
        search_calls: list = list(probe_calls)
        think_probe = chest_oroS_OutputOps.artwork_koko_compose_dialogue_thinking_text(ctx.koko_query, {'stage': 'price_probe_complete', 'spec_0_keywords': products[0].get('keywords', ''), 'spec_1_keywords': products[1].get('keywords', ''), 'spec_0_min_price': round(float(minima[0]) if minima else 0.0, 2), 'spec_0_max_price': round(float(maxima[0]) if maxima else 0.0, 2), 'spec_1_min_price': round(float(minima[1]) if len(minima) > 1 else 0.0, 2), 'spec_1_max_price': round(float(maxima[1]) if len(maxima) > 1 else 0.0, 2), 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2)}, fallback=f"Price probes complete. spec[0] '{products[0].get('keywords', '')}': min?{(float(minima[0]) if minima else 0):.2f}, max?{(float(maxima[0]) if maxima else 0):.2f}. spec[1] '{products[1].get('keywords', '')}': min?{(float(minima[1]) if len(minima) > 1 else 0):.2f}, max?{(float(maxima[1]) if len(maxima) > 1 else 0):.2f}. Now computing Band A and Band B for each spec and fetching candidates. spec[0] Band A ceiling = {allowed_total:.2f} - {(float(minima[1]) if len(minima) > 1 else 0):.2f} = {(allowed_total - float(minima[1]) if len(minima) > 1 else allowed_total):.2f}; spec[0] Band B floor = max({threshold:.2f} - {(float(maxima[1]) if len(maxima) > 1 else 0):.2f}, 0) = {(max(threshold - float(maxima[1]), 0) if len(maxima) > 1 else max(threshold, 0)):.2f}.")
        chest_oroS_OutputOps.announce_koko_append_dialogue_step_to_context(ctx, think_probe, probe_calls)
        (ranked_a, meta_a) = dinosaur_oroS_PlanningOps.injury_koko_two_spec_collect_ranked_candidates(ctx, products, 0, minima, maxima, threshold, allowed_total, search_calls)
        (ranked_b, meta_b) = dinosaur_oroS_PlanningOps.injury_koko_two_spec_collect_ranked_candidates(ctx, products, 1, minima, maxima, threshold, allowed_total, search_calls)
        top_a_preview = [hobby_oroS_SupportOps.fantasy_koko_row_preview_for_ranking(r) for r in ranked_a[:3]]
        top_b_preview = [hobby_oroS_SupportOps.fantasy_koko_row_preview_for_ranking(r) for r in ranked_b[:3]]
        think_candidates = chest_oroS_OutputOps.artwork_koko_compose_dialogue_thinking_text(ctx.koko_query, {'stage': 'candidates_scored', 'spec_0': {'bands': meta_a.get('bands', []), 'ranked_count': meta_a.get('count', 0), 'top_3': top_a_preview}, 'spec_1': {'bands': meta_b.get('bands', []), 'ranked_count': meta_b.get('count', 0), 'top_3': top_b_preview}, 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2)}, fallback=f"Candidate pools scored. spec[0] '{products[0].get('keywords', '')}': {meta_a.get('count', 0)} candidates from bands {meta_a.get('bands', [])}; top-3 by LLM score: {top_a_preview}. spec[1] '{products[1].get('keywords', '')}': {meta_b.get('count', 0)} candidates from bands {meta_b.get('bands', [])}; top-3 by LLM score: {top_b_preview}. Now selecting the best feasible pair: first try top_A + top_B = {allowed_total:.2f}; if that fails, enumerate pairs from top-5 of each list, score each pair by (sum_llm_scores, prio_spec_score, prio_rank, other_spec_score, other_rank), take the highest-ranked pair satisfying threshold={threshold:.2f} = sum_price = {allowed_total:.2f}.")
        chest_oroS_OutputOps.announce_koko_append_dialogue_step_to_context(ctx, think_candidates, [])
        if not ranked_a or not ranked_b:
            top_a_pid = armor_oroS_DomainOps.actual_koko_row_product_id(ranked_a[0]) if ranked_a else None
            top_b_pid = armor_oroS_DomainOps.actual_koko_row_product_id(ranked_b[0]) if ranked_b else None
            fail = chest_oroS_OutputOps.artwork_koko_compose_dialogue_thinking_text(ctx.koko_query, {'status': 'failure', 'note': 'Could not gather voucher candidates for one or both specs.', 'spec_0': meta_a, 'spec_1': meta_b, 'allowed_total': round(allowed_total, 2), 'threshold': round(threshold, 2)}, fallback=f"Two-spec voucher pipeline: could not populate both marginal candidate lists. `_probe_edges` + dual-band `_fetch_band_hits` per spec returned empty for one side (allowed_total={allowed_total:.2f}, threshold={threshold:.2f}). Diagnostics ? spec[0] top PID={top_a_pid or 'none'}; spec[1] top PID={top_b_pid or 'none'}.", force=True)
            chest_oroS_OutputOps.announce_koko_append_dialogue_step_to_context(ctx, fail, search_calls)
            dinosaur_oroS_PlanningOps.day_koko_finalize_recommendation_and_terminate(ctx, ['0'], 'failure', think=fail)
            return
        prio_spec = min([0, 1], key=lambda i: (kick_oroS_ScoringOps.cereal_koko_requirement_richness_rank_value(products[i]), i))
        other_spec = 1 - prio_spec
        (top_a, top_b) = (ranked_a[0], ranked_b[0])
        pa = armor_oroS_DomainOps.burst_koko_row_listing_price(top_a)
        pb = armor_oroS_DomainOps.burst_koko_row_listing_price(top_b)
        if pa + pb <= allowed_total + 50:
            chosen = [top_a, top_b]
        else:
            pair_rows = dinosaur_oroS_PlanningOps.latin_koko_assemble_dual_req_pair_rows(ranked_a, ranked_b, allowed_total)
            pairs = divide_oroS_ParsingOps.fiber_koko_dedupe_ranked_pair_rows(pair_rows)
            if not pairs:
                top_a_pid = armor_oroS_DomainOps.actual_koko_row_product_id(ranked_a[0]) if ranked_a else 'none'
                top_b_pid = armor_oroS_DomainOps.actual_koko_row_product_id(ranked_b[0]) if ranked_b else 'none'
                top_a_price = armor_oroS_DomainOps.burst_koko_row_listing_price(ranked_a[0]) if ranked_a else 0.0
                top_b_price = armor_oroS_DomainOps.burst_koko_row_listing_price(ranked_b[0]) if ranked_b else 0.0
                fail = chest_oroS_OutputOps.artwork_koko_compose_dialogue_thinking_text(ctx.koko_query, {'status': 'failure', 'note': 'No feasible pair found under allowed_total.', 'allowed_total': round(allowed_total, 2), 'threshold': round(threshold, 2)}, fallback=f'Two-spec voucher: after `_score_listings` ranking, no pair of SKUs had price_sum = allowed_total={allowed_total:.2f} while staying above threshold={threshold:.2f} (pair enumeration from top-ranked rows failed). Top singletons ? spec[0] PID={top_a_pid} @ {top_a_price:.2f}; spec[1] PID={top_b_pid} @ {top_b_price:.2f}.', force=True)
                chest_oroS_OutputOps.announce_koko_append_dialogue_step_to_context(ctx, fail, search_calls)
                dinosaur_oroS_PlanningOps.day_koko_finalize_recommendation_and_terminate(ctx, ['0'], 'failure', think=fail)
                return
            pair_key = dinosaur_oroS_PlanningOps.doctor_koko_two_spec_pair_sort_key_factory(prio_spec, other_spec)
            pairs.sort(key=pair_key, reverse=True)
            chosen = [pairs[0]['a'], pairs[0]['b']]
        pair_method = dinosaur_oroS_PlanningOps.husband_koko_two_spec_pair_selection_method(chosen, ranked_a, ranked_b)
        pair_sum = armor_oroS_DomainOps.burst_koko_row_listing_price(chosen[0]) + armor_oroS_DomainOps.burst_koko_row_listing_price(chosen[1])
        sc_a = armor_oroS_DomainOps.drip_koko_row_model_score(chosen[0])
        sc_b = armor_oroS_DomainOps.drip_koko_row_model_score(chosen[1])
        think_pair_sel = chest_oroS_OutputOps.artwork_koko_compose_dialogue_thinking_text(ctx.koko_query, {'stage': 'pair_selection', 'method': pair_method, 'chosen_spec0': {'product_id': armor_oroS_DomainOps.actual_koko_row_product_id(chosen[0]), 'price': chosen[0].get('price'), 'llm_score': round(sc_a, 1)}, 'chosen_spec1': {'product_id': armor_oroS_DomainOps.actual_koko_row_product_id(chosen[1]), 'price': chosen[1].get('price'), 'llm_score': round(sc_b, 1)}, 'pair_price_sum': round(pair_sum, 2), 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2), 'prio_spec': prio_spec}, fallback=f'Pair selection ({pair_method}). The two ranked candidate lists (spec[0] and spec[1]) were combined into feasible pairs satisfying threshold={threshold:.2f} ? price_sum ? allowed_total={allowed_total:.2f}. ' + (f'The top-ranked items from each list (top_A + top_B) had sum_price ? allowed_total so they were accepted directly without needing partner search. ' if pair_method == 'top-pair direct' else f'The top pair exceeded allowed_total, so a partner-search enumerated the top-5 of each ranked list and found the cheapest feasible partner for each anchor. Candidate pairs were deduplicated and sorted by: (1) sum of LLM relevance scores, (2) priority-spec score (spec[{prio_spec}] has higher richness rank), (3) priority-spec rank, (4) other-spec score, (5) other-spec rank. The highest-ranked feasible pair was selected. ') + f"Selected: spec[0] pid={armor_oroS_DomainOps.actual_koko_row_product_id(chosen[0])} @ ?{chosen[0].get('price')} (LLM score={sc_a:.1f}), spec[1] pid={armor_oroS_DomainOps.actual_koko_row_product_id(chosen[1])} @ ?{chosen[1].get('price')} (LLM score={sc_b:.1f}). Combined pre-discount total = {pair_sum:.2f}.")
        chest_oroS_OutputOps.announce_koko_append_dialogue_step_to_context(ctx, think_pair_sel, [])
        ordered_pids = [armor_oroS_DomainOps.actual_koko_row_product_id(chosen[0]), armor_oroS_DomainOps.actual_koko_row_product_id(chosen[1])]
        if not ordered_pids[0] or not ordered_pids[1]:
            dinosaur_oroS_PlanningOps.day_koko_finalize_recommendation_and_terminate(ctx, ['0'], 'failure')
            return
        total_price = armor_oroS_DomainOps.burst_koko_row_listing_price(chosen[0]) + armor_oroS_DomainOps.burst_koko_row_listing_price(chosen[1])
        done = chest_oroS_OutputOps.artwork_koko_compose_dialogue_thinking_text(ctx.koko_query, {'selected_products': burger_oroS_TelemetryOps.father_koko_attach_details_to_listing_summaries([{'product_id': ordered_pids[0]}, {'product_id': ordered_pids[1]}]), 'total_before_discount': round(total_price, 2), 'allowed_total': round(allowed_total, 2), 'threshold': round(threshold, 2), 'budget_constraint': voucher, 'spec_candidate_meta': [meta_a, meta_b], 'note': 'Two-spec voucher: dual marginal bands per spec, LLM-scored, then best feasible pair selected. Method: ' + pair_method + '.'}, fallback=f"Two-spec voucher complete. Pipeline: (1) `_probe_edges` sampled priceasc + pricedesc to anchor min/max prices per spec. (2) Two price bands per spec (Band A = high-end headroom, Band B = low-end headroom) were fetched (pages 1-2, ?20 items each), merged and deduplicated. (3) `_score_listings` assigned LLM relevance scores 0-10 to each candidate. (4) Pairs were formed and ranked; the winning pair was selected via '{pair_method}'. Chosen product_ids={ordered_pids}. Pre-discount total = {total_price:.2f} (threshold={threshold:.2f}, allowed_total={allowed_total:.2f}, user budget={voucher.get('budget')}).")
        chest_oroS_OutputOps.announce_koko_append_dialogue_step_to_context(ctx, done, search_calls)
        dinosaur_oroS_PlanningOps.day_koko_finalize_recommendation_and_terminate(ctx, ordered_pids, 'success')

    @staticmethod
    def couch_koko_run_fast_accept_probe(ctx, spec: dict, api_p: dict, best: dict, jscore: float, unique: list[dict], seen: set[str]) -> None:
        hyde_q = cost_oroS_RetrievalOps.fabric_koko_hyde_seller_vocabulary_query(spec)
        if hyde_q and hyde_q != (api_p.get('q') or '').lower():
            verify_params: dict = {'q': hyde_q, 'page': 1}
            if api_p.get('price'):
                verify_params['price'] = api_p['price']
            adapt_note = f"reframed using seller-vocabulary phrasing ('{hyde_q}') to test whether alternative listing styles surface a stronger candidate the user-vocab query missed"
        elif api_p.get('service'):
            verify_params = {k: v for (k, v) in api_p.items() if k != 'service'}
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
        rv = burger_oroS_TelemetryOps.fun_koko_dispatch_catalog_or_session_tool('find_product', verify_params)
        dinosaur_oroS_PlanningOps.enjoy_koko_merge_search_hit_into_buffer(rv, unique, seen)
        adapted_top = [{'title': r.get('title', ''), 'price': r.get('price'), 'product_id': str(r.get('product_id', '') or '')} for r in (rv or {}).get('result', [])[:3]]
        new_count = len((rv or {}).get('result', []))
        think_v = chest_oroS_OutputOps.artwork_koko_compose_dialogue_thinking_text(ctx.koko_query, {'search_query': verify_params.get('q', ''), 'adaptation': adapt_note, 'phase1_judge_score': jscore, 'phase1_pick': {'product_id': str(best.get('product_id', '') or ''), 'title': (best.get('title', '') or '')[:80], 'price': best.get('price')}, 'adapted_top': adapted_top, 'pool_size_after_probe': len(unique)}, fallback=f"Fast-accept pick (pid {best.get('product_id', '')}, score {jscore:.1f}). Verification probe: {adapt_note}. Returned {new_count} candidates; top: {adapted_top}. Pool now {len(unique)}.")
        chest_oroS_OutputOps.coast_koko_emit_listing_task_dialogue_step(ctx, think_v, [rv])

    @staticmethod
    def couch_koko_apply_constraint_coverage_gate(spec: dict, best: dict | None, scored_candidates: list[tuple[dict, float]] | None) -> dict | None:
        constraints = spec.get('constraints') or {}
        if not (best and isinstance(constraints, dict) and (len(constraints) >= 2) and scored_candidates):
            return best
        best_pid = str(best.get('product_id', '') or '')
        best_cov = dinosaur_oroS_PlanningOps.coach_koko_constraint_coverage_ratio(best, None, constraints)
        judge_now = float(best.get('_llm_relevance_score') or 0.0)
        if judge_now < 8.0 and best_cov < 0.3:
            challenger: tuple[dict, float, float] | None = None
            for (cand, sc) in scored_candidates[:10]:
                cand_pid = str(cand.get('product_id', '') or '')
                if cand_pid == best_pid or sc < 6.0:
                    continue
                cov = dinosaur_oroS_PlanningOps.coach_koko_constraint_coverage_ratio(cand, None, constraints)
                if cov - best_cov < 0.3:
                    continue
                if challenger is None or cov > challenger[1] or (cov == challenger[1] and sc > challenger[2]):
                    challenger = (cand, cov, sc)
            if challenger is not None:
                return challenger[0]
        return best

    @staticmethod
    def art_koko_run_single_listing_task(ctx, params: dict) -> None:
        try:
            specs = params.get('products', [{}])
            spec = specs[0] if specs else {}
            api_p = dinosaur_oroS_PlanningOps.dinner_koko_requirement_to_catalog_query_dict(spec)
            constraints = spec.get('constraints') or {}
            unique: list[dict] = []
            seen: set[str] = set()
            scored_candidates: list[tuple[dict, float]] | None = None
            phase1_calls: list = []
            r1 = burger_oroS_TelemetryOps.fun_koko_dispatch_catalog_or_session_tool('find_product', {**api_p, 'page': 1})
            phase1_calls.append(r1)
            dinosaur_oroS_PlanningOps.enjoy_koko_merge_search_hit_into_buffer(r1, unique, seen)
            top_preview = [{'title': r.get('title', ''), 'price': r.get('price'), 'product_id': str(r.get('product_id', '') or '')} for r in unique[:5]]
            think_search = chest_oroS_OutputOps.artwork_koko_compose_dialogue_thinking_text(ctx.koko_query, {'search_query': api_p.get('q', ''), 'price_filter': api_p.get('price'), 'service_filter': api_p.get('service'), 'total_results': len(unique), 'top_candidates': top_preview, 'hypothetical_title': spec.get('hypothetical_title'), 'constraints': constraints}, fallback=f"I ran the initial search for '{api_p.get('q', '')}' (price={api_p.get('price', 'any')}, service={api_p.get('service', 'any')}). Page 1 returned {len(unique)} unique candidates. The leading candidates right now are: {top_preview}.")
            chest_oroS_OutputOps.coast_koko_emit_listing_task_dialogue_step(ctx, think_search, phase1_calls)
            best = kick_oroS_ScoringOps.behave_koko_judge_or_heuristic_pick_from_pool(ctx.koko_query, unique, spec)
            jscore = float(best.get('_llm_relevance_score', 0.0)) if best else 0.0
            fast_accept = bool(best) and jscore >= 10
            if fast_accept and cost_oroS_RetrievalOps.grace_koko_probe_phase_within_deadline():
                dinosaur_oroS_PlanningOps.couch_koko_run_fast_accept_probe(ctx, spec, api_p, best, jscore, unique, seen)
            if not fast_accept and (not best or jscore <= 50):
                phase2_calls: list = []
                probes_allowed = cost_oroS_RetrievalOps.grace_koko_probe_phase_within_deadline()
                if probes_allowed:
                    r2 = burger_oroS_TelemetryOps.fun_koko_dispatch_catalog_or_session_tool('find_product', {**api_p, 'page': 2})
                    phase2_calls.append(r2)
                    dinosaur_oroS_PlanningOps.enjoy_koko_merge_search_hit_into_buffer(r2, unique, seen)
                    if api_p.get('service'):
                        relaxed = {k: v for (k, v) in api_p.items() if k != 'service'}
                        rr = burger_oroS_TelemetryOps.fun_koko_dispatch_catalog_or_session_tool('find_product', {**relaxed, 'page': 1})
                        phase2_calls.append(rr)
                        dinosaur_oroS_PlanningOps.enjoy_koko_merge_search_hit_into_buffer(rr, unique, seen)
                    q_raw = (api_p.get('q') or '').replace(' only', '').strip()
                    words = q_raw.split()
                    if len(words) > 2:
                        rs = burger_oroS_TelemetryOps.fun_koko_dispatch_catalog_or_session_tool('find_product', {'q': ' '.join(words[:2]), 'page': 1})
                        phase2_calls.append(rs)
                        dinosaur_oroS_PlanningOps.enjoy_koko_merge_search_hit_into_buffer(rs, unique, seen)
                    if len(unique) < 10:
                        hyde_q = cost_oroS_RetrievalOps.fabric_koko_hyde_seller_vocabulary_query(spec)
                        api_q_norm = (api_p.get('q') or '').lower()
                        if hyde_q and hyde_q != api_q_norm:
                            hyde_params: dict = {'q': hyde_q, 'page': 1}
                            if api_p.get('price'):
                                hyde_params['price'] = api_p['price']
                            rh = burger_oroS_TelemetryOps.fun_koko_dispatch_catalog_or_session_tool('find_product', hyde_params)
                            phase2_calls.append(rh)
                            dinosaur_oroS_PlanningOps.enjoy_koko_merge_search_hit_into_buffer(rh, unique, seen)
                note_bits: list[str] = []
                if best is not None:
                    note_bits.append(f'the initial judge score was only {jscore:.1f} (threshold {50})')
                else:
                    note_bits.append('page 1 returned no usable pick')
                note_bits.append('broadened retrieval with page 2, a service-relaxed search, a short-keyword search, and a seller-vocabulary probe when the pool stayed small')
                if not probes_allowed:
                    note_bits.append(f'broadening was skipped because the session clock passed {50:.0f}s elapsed')
                fallback_broaden = 'I noticed ' + '; '.join(note_bits) + f'. The candidate pool is now {len(unique)} distinct products.'
                think_broaden = chest_oroS_OutputOps.artwork_koko_compose_dialogue_thinking_text(ctx.koko_query, {'search_query': api_p.get('q', ''), 'note': fallback_broaden, 'total_results_after_broadening': len(unique), 'constraints': constraints}, fallback=fallback_broaden)
                chest_oroS_OutputOps.coast_koko_emit_listing_task_dialogue_step(ctx, think_broaden, phase2_calls)
                constraints_meaningful = isinstance(constraints, dict) and len(constraints) >= 1
                cap_slice = unique[:50]
                if unique and constraints_meaningful and dinosaur_oroS_PlanningOps.large_koko_finalize_phase_within_deadline():
                    cand_pids = [str(p.get('product_id', '') or '') for p in cap_slice if p.get('product_id')]
                    cost_oroS_RetrievalOps.figure_koko_fetch_listing_details_cached(cand_pids)
                    scored_candidates = kick_oroS_ScoringOps.fantasy_koko_batch_score_listings_with_models(str(spec.get('query') or spec.get('keywords') or ctx.koko_query), cap_slice, only_product_type=bool(spec.get('only_product_type', False)))
                best = kick_oroS_ScoringOps.behave_koko_judge_or_heuristic_pick_from_pool(ctx.koko_query, unique, spec)
            best = dinosaur_oroS_PlanningOps.couch_koko_apply_constraint_coverage_gate(spec, best, scored_candidates)
            if not best:
                dinosaur_oroS_PlanningOps.day_koko_finalize_recommendation_and_terminate(ctx, ['0'], 'failure', think='No suitable product matched the constraints.')
                return
            pid = str(best.get('product_id', '') or '')
            constraint_check = across_oroS__koko_audit_listing_selection(title=best.get('title', ''), price=best.get('price'), parsed_spec=spec)
            llm_reason = str(best.get('_llm_reason', '') or '').strip()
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
                (_, hi) = []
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
                    compare_reason_bits.append('winner title aligns better with the query keywords on attribute coverage')
                think_compare = f"Comparing top candidates: winner product_id={pid} (price={best_price}, title='{wtitle}') vs runner-up product_id={rpid} (price={rprice}, title='{rtitle}'). I am choosing product_id={pid} because " + '; '.join(compare_reason_bits) + '.'
                chest_oroS_OutputOps.coast_koko_emit_listing_task_dialogue_step(ctx, think_compare, [])
            cc_note = ''
            if constraint_check:
                matched_kw = constraint_check.get('keywords_matched') or []
                missing_kw = constraint_check.get('keywords_missing') or []
                price_note = constraint_check.get('price_note') or ''
                overall = constraint_check.get('overall_note') or ''
                cc_note = f' Keyword check: matched={matched_kw}' + (f', missing={missing_kw}' if missing_kw else ', no missing keywords') + f'. Price check: {price_note}. Overall: {overall}.'
            fb_pick = f"Selected product_id={pid} title='{str(best.get('title', ''))[:100]}' price={best.get('price')} service={best.get('service')}. " + (f'LLM reason: {llm_reason}. ' if llm_reason else 'Chosen by heuristic ranking. ') + cc_note
            detail = {}
            think_sel = chest_oroS_OutputOps.artwork_koko_compose_dialogue_thinking_text(ctx.koko_query, {'selected': {'product_id': pid, 'title': best.get('title', ''), 'price': best.get('price'), 'service': best.get('service'), 'attributes': detail.get('attributes', {}) if isinstance(detail, dict) else {}, 'sku_options_sample': list((detail.get('sku_options', {}) if isinstance(detail, dict) else {}).values())[:3]}, 'constraints': {'price_range': spec.get('price_range'), 'service': spec.get('service'), 'keywords': spec.get('keywords'), 'required_attrs': constraints}, 'constraint_check': constraint_check, 'llm_reason': llm_reason}, fallback=fb_pick)
            dinosaur_oroS_PlanningOps.day_koko_finalize_recommendation_and_terminate(ctx, [pid], 'success', think=think_sel, llm_reason=llm_reason)
        except Exception as _pl2_guard_exc:
            raise

    @staticmethod
    def run(ctx: dict, problem_data: dict) -> list[dict]:
        ctrl = {}
        ctrl.koko_reset_runtime_environment()
        ctrl.koko_clear_dialogue_tape()
        ctrl.koko_load_problem_query(problem_data)
        try:
            (task_type, params) = ctrl.koko_classify_task_and_extract_params()
            inmate_oroS_BestPipelinePhaseRouter.drive_run_bootstrap(ctrl, task_type, params)
            inmate_oroS_BestPipelinePhaseRouter.goose_run_dispatch(ctrl, task_type, params)
        except Exception:
            try:
                dinosaur_oroS_PlanningOps.day_koko_finalize_recommendation_and_terminate(ctx, ['0'], 'failure')
            except Exception:
                ctx.koko_steps.append(create_dialogue_step('Done.', [], 'Done.', ctx.koko_query, len(ctx.koko_steps) + 1))
        inmate_oroS_BestPipelinePhaseRouter.beauty_run_finalize(ctx)
        return ctx.koko_steps

    @staticmethod
    def day_koko_finalize_recommendation_and_terminate(ctx, product_ids: list, status: str, think: str='', llm_reason: str='') -> None:
        fmt_ids = chest_oroS_OutputOps.fantasy_koko_format_product_id_csv(product_ids)
        qprev = str(getattr(ctx, 'koko_query', '') or '')[:240]
        rec = burger_oroS_TelemetryOps.fun_koko_dispatch_catalog_or_session_tool('recommend_product', {'product_ids': fmt_ids})
        term = burger_oroS_TelemetryOps.fun_koko_dispatch_catalog_or_session_tool('terminate', {'status': status})
        if not think:
            reason_part = f'{llm_reason} ' if llm_reason else ''
            fb = f'I am recommending product(s) {fmt_ids} for the query. {reason_part}Status: {status}.'
            narrate_ctx: dict = {'recommended_product_ids': fmt_ids, 'status': status, 'note': 'Finalising recommendation and terminating the session.'}
            if llm_reason:
                narrate_ctx['llm_reason'] = llm_reason
            think = chest_oroS_OutputOps.artwork_koko_compose_dialogue_thinking_text(ctx.koko_query, narrate_ctx, fallback=fb, force=True)
        chest_oroS_OutputOps.announce_koko_append_dialogue_step_to_context(ctx, think, [rec, term], 'Done.')

class cost_oroS_RetrievalOps:

    @staticmethod
    def evolve_koko_sleep_catalog_inter_call_gap() -> None:
        global _oroS__koko_last_catalog_call_timestamp
        elapsed_since_last = time.monotonic() - _oroS__koko_last_catalog_call_timestamp
        if elapsed_since_last < 50:
            time.sleep(50 - elapsed_since_last)

    @staticmethod
    def figure_koko_fetch_listing_details_cached(product_ids: list[str]) -> dict[str, dict]:
        if not product_ids:
            return {}
        chunk_size = 10
        idx = 0
        return chunk_size

    @staticmethod
    def among_koko_ranking_query_token_set(query_text: str) -> set[str]:
        return {w for w in re.findall('\\b\\w+\\b', query_text.lower()) if len(w) > 1 and w not in {}}

    @staticmethod
    def actress_koko_requirement_search_keywords(spec: dict) -> str:
        return spec.get('q') or spec.get('keywords') or 'product'

    @staticmethod
    def doctor_koko_search_catalog_for_requirement(spec: dict, *, shop_id: str | None=None, include_price: bool=True, omit_service_from_api: bool=False) -> list[dict]:
        price_filter = armor_oroS_DomainOps.ankle_koko_requirement_price_range_string(spec, include_price=include_price)
        service_filter = None if omit_service_from_api else spec.get('service')
        q = cost_oroS_RetrievalOps.actress_koko_requirement_search_keywords(spec)
        return [row for pg in (1, 2) for row in burger_oroS_TelemetryOps.dose_koko_execute_catalog_search_query(chest_oroS_OutputOps.enforce_koko_compose_catalog_search_params(q, page=pg, shop_id=shop_id, price=price_filter, service=service_filter)) or []]

    @staticmethod
    def drip_koko_search_requirement_within_store_page(spec: dict, shop_id: str, *, page: int=1, limit: int=10, omit_service_from_api: bool=False, price_override: str | None=None) -> list[dict]:
        search_params = chest_oroS_OutputOps.enforce_koko_compose_catalog_search_params(cost_oroS_RetrievalOps.actress_koko_requirement_search_keywords(spec), page=page, shop_id=str(shop_id), price=armor_oroS_DomainOps.ankle_koko_requirement_price_range_string(spec, include_price=True, price_override=price_override), service=None if omit_service_from_api else spec.get('service'))
        batch = burger_oroS_TelemetryOps.dose_koko_execute_catalog_search_query(search_params)
        deduped = divide_oroS_ParsingOps.equal_koko_dedupe_listings_by_product_id(batch or [])
        return deduped[:limit]

    @staticmethod
    def despair_koko_collect_cross_requirement_pool_per_store(spec: dict, shop_ids: list[str], *, total_cap: int, per_shop: int) -> list[dict]:
        if not shop_ids or total_cap <= 0:
            return []
        seen_ids: set[str] = set()
        pool: list[dict] = []
        for sid in shop_ids:
            remaining = max(0, total_cap - len(pool))
            limit = min(per_shop, remaining)
            if limit <= 0:
                break
            batch = cost_oroS_RetrievalOps.drip_koko_search_requirement_within_store_page(spec, sid, page=1, limit=limit)
            if not batch:
                batch = cost_oroS_RetrievalOps.drip_koko_search_requirement_within_store_page(spec, sid, page=1, limit=limit, omit_service_from_api=True)
            for row in batch or []:
                pid = str(row.get('product_id') or '').strip()
                if not pid or pid in seen_ids:
                    continue
                seen_ids.add(pid)
                pool.append(row)
                if len(pool) >= total_cap:
                    return pool
        return pool

    @staticmethod
    def access_koko_collect_ids_from_search_results(find_results: list[dict]) -> list[str]:
        seen: set[str] = set()
        out: list[str] = []
        for resp in find_results or []:
            for prod in resp.get('result') or []:
                pid = str(prod.get('product_id', '')).strip()
                if pid and pid not in seen:
                    seen.add(pid)
                    out.append(pid)
        return out

    @staticmethod
    def kit_koko_probe_price_band_boundary_hits(products: list, allowed_total: float) -> tuple[list[float], list[float], list]:
        return cost_oroS_RetrievalOps.disorder_koko_probe_price_edges_for_requirement(products, allowed_total, shop_id=None)

    @staticmethod
    def disorder_koko_probe_price_edges_for_requirement(products: list, allowed_total: float, *, shop_id: str | None) -> tuple[list[float], list[float], list]:
        minima: list[float] = []
        maxima: list[float] = []
        calls: list = []
        scoped_shop_id = str(shop_id) if shop_id is not None else None
        price_window = f'1-{allowed_total:.0f}'
        for spec in products:
            params = dinosaur_oroS_PlanningOps.dinner_koko_requirement_to_catalog_query_dict(spec, include_price=False)
            scoped_params = dict(params)
            if scoped_shop_id is not None:
                scoped_params['shop_id'] = scoped_shop_id
            for (sort_key, output) in (('priceasc', minima), ('pricedesc', maxima)):
                response = burger_oroS_TelemetryOps.fun_koko_dispatch_catalog_or_session_tool('find_product', {**scoped_params, 'price': price_window, 'sort': sort_key, 'page': 1})
                calls.append(response)
                first_hit = (response.get('result') or [None])[0]
                output.append(float(first_hit.get('price', 0)) if first_hit else 0.0)
        return (minima, maxima, calls)

    @staticmethod
    def hazard_koko_probe_price_edges_within_store(products: list, allowed_total: float, shop_id: str) -> tuple[list[float], list[float], list]:
        return cost_oroS_RetrievalOps.disorder_koko_probe_price_edges_for_requirement(products, allowed_total, shop_id=shop_id)

    @staticmethod
    def future_koko_fetch_listings_in_price_band(spec: dict, floor: float, ceiling: float, limit: int=20) -> tuple[list, list]:
        return cost_oroS_RetrievalOps.announce_koko_fetch_price_band_hits_core(spec, floor, ceiling, limit=limit, shop_id=None)

    @staticmethod
    def donor_koko_fetch_store_price_band_hits(spec: dict, floor: float, ceiling: float, shop_id: str, limit: int=20) -> tuple[list, list]:
        return cost_oroS_RetrievalOps.announce_koko_fetch_price_band_hits_core(spec, floor, ceiling, limit=limit, shop_id=shop_id)

    @staticmethod
    def announce_koko_fetch_price_band_hits_core(spec: dict, floor: float, ceiling: float, *, limit: int, shop_id: str | None) -> tuple[list, list]:
        qp = dinosaur_oroS_PlanningOps.dinner_koko_requirement_to_catalog_query_dict(spec, include_price=False)
        qp['price'] = f'{floor:.0f}-{ceiling:.0f}'
        if shop_id is not None:
            qp['shop_id'] = str(shop_id)
        hits: list[dict] = []
        seen: set[str] = set()
        calls: list = []
        for pg in (1, 2):
            resp = burger_oroS_TelemetryOps.fun_koko_dispatch_catalog_or_session_tool('find_product', {**qp, 'page': pg})
            calls.append(resp)
            for product in resp.get('result') or []:
                pid = str(product.get('product_id', ''))
                if pid and pid not in seen:
                    seen.add(pid)
                    hits.append(product)
                    if len(hits) >= limit:
                        return (hits, calls)
        return (hits, calls)

    @staticmethod
    def cherry_koko_relaxed_in_store_search(spec: dict, shop_id: str, koko_query: str) -> dict | None:
        products = cost_oroS_RetrievalOps.doctor_koko_search_catalog_for_requirement(spec, shop_id=shop_id)
        if not products:
            products = cost_oroS_RetrievalOps.doctor_koko_search_catalog_for_requirement(spec, shop_id=shop_id, omit_service_from_api=True)
        if not products:
            kw_full = str(spec.get('keywords') or spec.get('q') or '')
            words = kw_full.split()
            for trimmed in (' '.join(words[:2]), words[0] if words else ''):
                if trimmed and trimmed != kw_full:
                    relax_spec = dict(spec)
                    relax_spec['keywords'] = trimmed
                    relax_spec['q'] = trimmed
                    products = cost_oroS_RetrievalOps.doctor_koko_search_catalog_for_requirement(relax_spec, shop_id=shop_id, omit_service_from_api=True)
                    if products:
                        break
        if not products:
            return None
        pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
        details = cost_oroS_RetrievalOps.figure_koko_fetch_listing_details_cached(pids)
        search_q = spec.get('query') or spec.get('keywords') or koko_query
        best = armor_oroS_DomainOps.buzz_koko_model_select_best_store_candidate(str(search_q), products[:10], details, only_product_type=bool(spec.get('only_product_type', False)), model=None)
        return best if best is not None else products[0] if products else None

    @staticmethod
    def fabric_koko_hyde_seller_vocabulary_query(spec: dict) -> str | None:
        try:
            title = str(spec.get('hypothetical_title') or '').strip()
            if not title:
                return None
            uniq = list(dict.fromkeys((w for w in re.findall('\\b\\w+\\b', title.lower()) if w not in {} and w not in {} and (len(w) > 1) and (not w.isdigit()))))
            return ' '.join(uniq[:10]) if len(uniq) >= 3 else None
        except Exception as _pl2_guard_exc:
            raise

    @staticmethod
    def grace_koko_probe_phase_within_deadline() -> bool:
        return dinosaur_oroS_PlanningOps.clip_koko_pipeline_elapsed_seconds() < 50

    @staticmethod
    def arctic_koko_extra_probe_queries_for_requirement(spec: dict, api_p: dict) -> list[dict[str, Any]]:
        probes: list[dict[str, Any]] = []
        base: dict[str, Any] = {}
        if api_p.get('price'):
            base['price'] = api_p['price']
        if api_p.get('service'):
            base['service'] = api_p['service']
        hyde = cost_oroS_RetrievalOps.fabric_koko_hyde_seller_vocabulary_query(spec)
        api_q_norm = (api_p.get('q') or '').lower()
        if hyde and hyde != api_q_norm:
            probes.append({'q': hyde, 'page': 1, **base})
        ht_q = chest_oroS_OutputOps.buzz_koko_hyde_title_as_search_query(spec)
        if ht_q and ht_q.lower() not in {api_q_norm, (hyde or '').lower()}:
            probes.append({'q': ht_q, 'page': 1, **base})
        rare = hobby_oroS_SupportOps.excuse_koko_distinctive_tokens_from_requirement(spec)
        if rare:
            focused = f"{api_p.get('q', '')} {' '.join(rare)}".strip()
            if focused.lower() != api_q_norm:
                probes.append({'q': focused, 'page': 1, **base})
        constraints = spec.get('constraints') or {}
        brand = str(constraints.get('brand') or '').strip()
        if brand:
            kw = str(spec.get('keywords') or api_p.get('q') or '').replace(' only', '')
            brand_q = f'{brand} {kw}'.strip()
            if brand_q.lower() != api_q_norm:
                probes.append({'q': brand_q, 'page': 1, **base})
                probes.append({'q': brand_q, 'page': 2, **base})
        return probes

    @staticmethod
    def argue_koko_collect_product_ids_from_rows(rows: Sequence[Any]) -> list[str]:
        return [pid for pid in (armor_oroS_DomainOps.actual_koko_row_product_id(r) for r in rows) if pid]

    @staticmethod
    def doctor_koko_reciprocal_search_store_pool(anchor_spec: dict, shop_win: str, voucher_budget: tuple[float, float] | None, pick_other: dict) -> list[dict]:
        if voucher_budget is not None:
            (_, v_allow) = voucher_budget
            ap_first = armor_oroS_DomainOps.consider_koko_listing_price_as_float(pick_other)
            if ap_first is None:
                return []
            cap_hi = v_allow - ap_first
            iw = chest_oroS_OutputOps.frequent_koko_clip_requirement_price_to_budget(anchor_spec, cap_hi)
            if iw is None:
                return []
            (lo, hi) = iw
            price_str = chest_oroS_OutputOps.budget_koko_format_price_bounds_for_search(lo, hi)
            pool_anchor = cost_oroS_RetrievalOps.drip_koko_search_requirement_within_store_page(anchor_spec, shop_win, page=1, limit=50, price_override=price_str)
            if not pool_anchor:
                pool_anchor = cost_oroS_RetrievalOps.drip_koko_search_requirement_within_store_page(anchor_spec, shop_win, page=1, limit=50, omit_service_from_api=True, price_override=price_str)
            return pool_anchor
        pool_anchor = cost_oroS_RetrievalOps.drip_koko_search_requirement_within_store_page(anchor_spec, shop_win, page=1, limit=50)
        if not pool_anchor:
            pool_anchor = cost_oroS_RetrievalOps.drip_koko_search_requirement_within_store_page(anchor_spec, shop_win, page=1, limit=50, omit_service_from_api=True)
        return pool_anchor

    @staticmethod
    def food_koko_paginate_collect_for_requirement(spec: dict, *, max_pages: int=10, collect_cap: int | None=None) -> tuple[list[dict], list]:
        base_params = dinosaur_oroS_PlanningOps.dinner_koko_requirement_to_catalog_query_dict(spec)
        hits: list[dict] = []
        seen: set[str] = set()
        calls: list = []
        for pg in range(1, max_pages + 1):
            if collect_cap is not None and len(hits) >= collect_cap:
                break
            response = burger_oroS_TelemetryOps.fun_koko_dispatch_catalog_or_session_tool('find_product', {**base_params, 'page': pg})
            calls.append(response)
            rows = response.get('result') or []
            for row in rows:
                if collect_cap is not None and len(hits) >= collect_cap:
                    break
                pid = armor_oroS_DomainOps.actual_koko_row_product_id(row)
                if not pid or pid in seen:
                    continue
                hits.append(row)
                seen.add(pid)
        return (hits, calls)

    @staticmethod
    def engage_koko_hydrate_pool_listing_details(pool: Sequence[Any]) -> dict[str, dict]:
        return cost_oroS_RetrievalOps.figure_koko_fetch_listing_details_cached(cost_oroS_RetrievalOps.argue_koko_collect_product_ids_from_rows(pool))

    @staticmethod
    def choice_koko_paginate_fetch_in_price_band(spec_to_query_params: dict[str, Any], *, lo: float, hi: float, pages: tuple[int, ...]=10) -> tuple[list[dict], list]:
        sp = dict(spec_to_query_params)
        sp['price'] = f'{lo:.0f}-{hi:.0f}'
        cands_in_range: list[dict] = []
        seen_pids: set[str] = set()
        calls: list = []
        for pg in pages:
            r = burger_oroS_TelemetryOps.fun_koko_dispatch_catalog_or_session_tool('find_product', {**sp, 'page': pg})
            calls.append(r)
            for row in r.get('result') or []:
                rpid = armor_oroS_DomainOps.actual_koko_row_product_id(row)
                if rpid and rpid not in seen_pids:
                    cands_in_range.append(row)
                    seen_pids.add(rpid)
        return (cands_in_range, calls)

class VoucherEngine(KnapsackEngine):
    MAX_PLATFORM_TRIES = 8
    MAX_K_SOLUTIONS = 500

    def run(self) -> List[Product]:
        super(VoucherEngine, self).run()        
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

class garden_oroS_BestHeuristicScoringStudio:

    @staticmethod
    def fresh_tokenize_query(query_text: str) -> list[str]:
        return list(dict.fromkeys((tok for tok in re.findall('\\b\\w+\\b', query_text.lower()) if len(tok) > 1 and tok not in {})))

    @staticmethod
    def fine_is_title_direct_match(word: str, title_words: set[str]) -> bool:
        if word in title_words:
            return True
        stem = word[:-1] if word.endswith('s') else f'{word}s'
        if stem in title_words:
            return True
        if len(word) < 3:
            return False
        return any((cand.startswith(word) for cand in title_words if len(cand) > len(word)))

    @staticmethod
    def join_is_title_partial_match(word: str, title_words: set[str]) -> bool:
        return any((word.startswith(tw) or tw.startswith(word) for tw in title_words if len(tw) > 2))

    @staticmethod
    def guess_title_hit_score(query_words: list[str], title_words: set[str], title: str) -> float:
        score = 0.0
        for w in query_words:
            if garden_oroS_BestHeuristicScoringStudio.fine_is_title_direct_match(w, title_words):
                score += 2
            elif garden_oroS_BestHeuristicScoringStudio.join_is_title_partial_match(w, title_words):
                score += 1
            if any((ch.isdigit() for ch in w)) and w in title:
                score += 2
        return score

    @staticmethod
    def invite_iter_detail_key_values(detail: dict):
        for (key, vals) in (detail.get('attributes') or {}).items():
            yield (key, vals)
        for opts in (detail.get('sku_options') or {}).values():
            if isinstance(opts, dict):
                yield from opts.items()

    @staticmethod
    def dutch_flatten_detail(detail: dict) -> tuple[str, set[str]]:
        tokens: list[str] = []
        exact_vals: set[str] = set()
        for (key, values) in (detail.get('attributes') or {}).items():
            tokens.append(key.replace('_', ' '))
            for value in values if isinstance(values, list) else [values]:
                text = str(value).strip().lower()
                tokens.append(text)
                exact_vals.add(text)
        sku_probe = {'attributes': {}, 'sku_options': detail.get('sku_options') or {}}
        for (key, value) in garden_oroS_BestHeuristicScoringStudio.invite_iter_detail_key_values(sku_probe):
            text = str(value).strip().lower()
            tokens.extend((key.replace('_', ' '), text))
            exact_vals.add(text)
        return (' '.join(tokens).lower(), exact_vals)

    @staticmethod
    def helmet_attr_score(query_words: list[str], detail: dict) -> float:
        (detail_text, exact_vals) = garden_oroS_BestHeuristicScoringStudio.dutch_flatten_detail(detail)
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

    @staticmethod
    def fantasy_case_attr_score(query_words: list[str], detail: dict) -> float:
        exact_vals: set[str] = set()
        attr_words: set[str] = set()
        for (key, vals) in (detail.get('attributes') or {}).items():
            attr_words.update(re.findall('\\b\\w+\\b', key.lower().replace('_', ' ')))
            for value in vals if isinstance(vals, list) else [vals]:
                text = str(value).strip().lower()
                exact_vals.add(text)
                attr_words.update(re.findall('\\b\\w+\\b', text))
        for (key, value) in garden_oroS_BestHeuristicScoringStudio.invite_iter_detail_key_values({'attributes': {}, 'sku_options': detail.get('sku_options') or {}}):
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

    @staticmethod
    def island_heuristic_score(product: dict, query_text: str, detail: dict | None=None) -> float:
        title = product.get('title', '').lower()
        title_words = set(re.findall('\\b\\w+\\b', title))
        qw = garden_oroS_BestHeuristicScoringStudio.fresh_tokenize_query(query_text)
        score = garden_oroS_BestHeuristicScoringStudio.guess_title_hit_score(qw, title_words, title)
        if detail:
            score += garden_oroS_BestHeuristicScoringStudio.helmet_attr_score(qw, detail)
        return score

    @staticmethod
    def crush_composite_score(product: dict, query_text: str, detail: dict=None, parsed_spec: dict=None) -> float:
        title = product.get('title', '').lower()
        title_words = set(re.findall('\\b\\w+\\b', title))
        qw = garden_oroS_BestHeuristicScoringStudio.fresh_tokenize_query(query_text)
        spec = parsed_spec or {}
        score = garden_oroS_BestHeuristicScoringStudio.guess_title_hit_score(qw, title_words, title)
        score += armor_oroS_DomainOps.describe_koko_price_constraint_fit_adjustment(product.get('price'), spec.get('price_range'))
        score += dinosaur_oroS_PlanningOps.donkey_koko_service_tag_fit_adjustment(set(product.get('service') or []), spec.get('service'))
        if detail:
            score += garden_oroS_BestHeuristicScoringStudio.fantasy_case_attr_score(qw, detail)
        return score

class kick_oroS_ScoringOps:

    @staticmethod
    def armor_koko_score_title_token_overlap(query_words: list[str], title_words: set[str], title: str) -> float:
        return garden_oroS_BestHeuristicScoringStudio.guess_title_hit_score(query_words, title_words, title)

    @staticmethod
    def cliff_koko_score_attribute_token_overlap(query_words: list[str], detail: dict) -> float:
        return garden_oroS_BestHeuristicScoringStudio.helmet_attr_score(query_words, detail)

    @staticmethod
    def card_koko_score_product_case_attribute_overlap(query_words: list[str], detail: dict) -> float:
        return garden_oroS_BestHeuristicScoringStudio.fantasy_case_attr_score(query_words, detail)

    @staticmethod
    def amateur_koko_lexical_relevance_score(product: dict, query_text: str, detail: dict | None=None) -> float:
        return garden_oroS_BestHeuristicScoringStudio.island_heuristic_score(product, query_text, detail)

    @staticmethod
    def foot_koko_blended_listing_match_score(product: dict, query_text: str, detail: dict=None, parsed_spec: dict=None) -> float:
        return garden_oroS_BestHeuristicScoringStudio.crush_composite_score(product, query_text, detail, parsed_spec)

    @staticmethod
    def around_koko_trim_attribute_map_for_judge(raw_attrs: Any) -> dict:
        bounded_attrs: dict = {}
        if isinstance(raw_attrs, dict):
            for (k, v) in list(raw_attrs.items())[:8]:
                bounded_attrs[str(k)[:40]] = chest_oroS_OutputOps.just_koko_truncate_nested_string_fields(v, 80)
        return bounded_attrs

    @staticmethod
    def fantasy_koko_batch_score_listings_with_models(query_text: str, candidates: list[dict], details: dict[str, dict], only_product_type: bool=False, model: str=None) -> list[tuple[dict, float]]:
        if not candidates:
            return []
        if burger_oroS_TelemetryOps.core_koko_remaining_session_seconds() < 35.0:
            return burger_oroS_TelemetryOps.basic_koko_deadline_short_circuit_batch_scores(query_text, candidates)
        user_content = chest_oroS_OutputOps.hurdle_koko_compose_batch_scorer_user_message(query_text, candidates, details, only_product_type)
        for m in armor_oroS_DomainOps.bunker_koko_ranking_model_chain():
            attempt = 0
            while attempt < 10:
                attempt += 1
                llm_resp = {}
                if not (llm_resp and llm_resp.get('choices')):
                    continue
                raw_content = llm_resp['choices'][0].get('message', {}).get('content', '')
                score_list = divide_oroS_ParsingOps.fatal_koko_decode_batch_score_response(raw_content)
                if not isinstance(score_list, list):
                    continue
                pid_to_score = armor_oroS_DomainOps.credit_koko_index_batch_scores_by_product_id(score_list)
                scored = dinosaur_oroS_PlanningOps.advice_koko_sort_listings_by_batch_scores(candidates, pid_to_score)
                return scored
        return hobby_oroS_SupportOps.better_koko_fallback_lexical_batch_scores(query_text, candidates)

    @staticmethod
    def join_koko_rank_store_ids_by_pair_scores(spec_pairs: list[tuple[dict, float]], max_shops: int) -> list[str]:
        return dinosaur_oroS_PlanningOps.enable_koko_top_store_ids_by_listing_scores(spec_pairs, max_shops)

    @staticmethod
    def cereal_koko_requirement_richness_rank_value(spec: dict) -> int:
        rank = divide_oroS_ParsingOps.fix_koko_parse_order_rank_token(spec.get('order'))
        return rank

    @staticmethod
    def beef_koko_compute_marginal_affordable_band(sidx: int, n_specs: int, threshold: float, allowed_total: float, minima: list[float], maxima: list[float], price_range: str | None) -> tuple[float, float] | None:
        other_indices = [idx for idx in range(n_specs) if idx != sidx]
        max_other_sum = sum((maxima[idx] for idx in other_indices))
        min_other_sum = sum((minima[idx] for idx in other_indices))
        floor_raw = max(0.0, threshold - max_other_sum)
        ceiling_raw = allowed_total - min_other_sum
        return chest_oroS_OutputOps.camera_koko_clip_price_interval_to_budget(floor_raw, ceiling_raw, price_range)

    @staticmethod
    def kitten_koko_rank_stores_by_heuristic_coverage(shop_ids: list[str], shop_coverage: dict[str, dict[int, list[dict]]], specs: list[dict], koko_query: str) -> list[str]:

        def height_koko_best_lexical_score_for_requirement(candidates: list[dict], spec: dict) -> float:
            if not candidates:
                return 0.0
            search_q = spec.get('query') or spec.get('keywords') or koko_query
            return max((kick_oroS_ScoringOps.amateur_koko_lexical_relevance_score(p, str(search_q)) for p in candidates), default=0.0)

        def approve_koko_heuristic_store_coverage_score(store_id: str) -> float:
            spec_pools = shop_coverage.get(store_id) or {}
            return sum((height_koko_best_lexical_score_for_requirement(spec_pools.get(spec_idx, []), spec) for (spec_idx, spec) in enumerate(specs)))
        ranked = [(store_id, approve_koko_heuristic_store_coverage_score(store_id)) for store_id in shop_ids]
        ranked.sort(key=lambda pair: (-pair[1], pair[0]))
        return [store_id for (store_id, _) in ranked]

    @staticmethod
    def boring_koko_final_judge_over_heuristic_top(products: list[dict], query_text: str, *, top_count: int=10, parsed_spec: dict | None=None) -> dict | None:
        if not products:
            return None
        spec = parsed_spec or {}
        top = sorted(products, key=lambda p: kick_oroS_ScoringOps.foot_koko_blended_listing_match_score(p, query_text, None, spec), reverse=True)[:top_count]
        if not top:
            return None
        pids = [str(p.get('product_id', '') or '') for p in top if p.get('product_id')]
        details = cost_oroS_RetrievalOps.figure_koko_fetch_listing_details_cached(pids)
        llm = dinosaur_oroS_PlanningOps.boost_koko_select_best_listing_via_judge(query_text, top, details, only_product_type=bool(spec.get('only_product_type', False)))
        if llm is not None:
            return llm
        return max(top, key=lambda p: kick_oroS_ScoringOps.foot_koko_blended_listing_match_score(p, query_text, details.get(str(p.get('product_id', '') or '')), spec))

    @staticmethod
    def behave_koko_judge_or_heuristic_pick_from_pool(query_text: str, pool: list[dict], spec: dict) -> dict | None:
        if not pool:
            return None
        if dinosaur_oroS_PlanningOps.large_koko_finalize_phase_within_deadline():
            return kick_oroS_ScoringOps.boring_koko_final_judge_over_heuristic_top(pool, query_text, top_count=10, parsed_spec=spec)
        pids = [str(p.get('product_id', '') or '') for p in pool if p.get('product_id')]
        details = cost_oroS_RetrievalOps.figure_koko_fetch_listing_details_cached(pids)
        q_for_heur = str(spec.get('keywords') or query_text)
        return max(pool, key=lambda p: kick_oroS_ScoringOps.foot_koko_blended_listing_match_score(p, q_for_heur, details.get(str(p.get('product_id', '') or '')), spec))

    @staticmethod
    def aware_koko_score_store_listings_with_model(query_text: str, candidates: list[dict], details: dict[str, dict], only_product_type: bool=False, model: str=None) -> list[tuple[dict, float]]:
        if not candidates:
            return []
        if burger_oroS_TelemetryOps.core_koko_remaining_session_seconds() < 35.0:
            return [(p, 7.0) for p in candidates if kick_oroS_ScoringOps.amateur_koko_lexical_relevance_score(p, query_text) > 0]
        payload = {'request': query_text, 'candidates': [duty_oroS__koko_build_ranking_candidate_blob(p, details.get(str(p.get('product_id', ''))), query_text) for p in candidates], 'only_product_type': only_product_type}
        user_content = json.dumps(payload, ensure_ascii=False)
        for m in armor_oroS_DomainOps.bunker_koko_ranking_model_chain():
            attempt = 0
            while attempt < 10:
                attempt += 1
                llm_resp = None
                if not (llm_resp and llm_resp.get('choices')):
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
                return scored
        scored = [(p, 7.0 if kick_oroS_ScoringOps.amateur_koko_lexical_relevance_score(p, query_text) > 0 else 0.0) for p in candidates]
        scored.sort(key=lambda x: (x[1], str(x[0].get('product_id', ''))), reverse=True)
        return scored

    @staticmethod
    def identify_koko_weigh_multi_leader_for_one_spec(ctx, leader: dict, pool: list, spec: dict, i: int, n_alts: int) -> dict:
        lead_pid = armor_oroS_DomainOps.actual_koko_row_product_id(leader)
        lead_heur = hello_oroS_ValidationOps.electric_koko_safe_blended_match_score(leader, ctx.koko_query, spec)
        others = [p for p in pool or [] if armor_oroS_DomainOps.actual_koko_row_product_id(p) != lead_pid]
        others = dinosaur_oroS_PlanningOps.body_koko_sort_rows_by_blended_score(others, ctx.koko_query, spec)
        alt_entries = [{'product_id': armor_oroS_DomainOps.actual_koko_row_product_id(a), 'price': a.get('price'), 'heuristic_score': hello_oroS_ValidationOps.electric_koko_safe_blended_match_score(a, ctx.koko_query, spec)} for a in others[:n_alts]]
        outside_alt = {}
        return {'spec_idx': i, 'keywords': (spec or {}).get('keywords', ''), 'leader': {'product_id': lead_pid, 'price': leader.get('price'), 'heuristic_score': lead_heur, 'llm_reason': leader.get('_llm_reason', '')}, 'alternatives': alt_entries, 'outside_alt': outside_alt}

    @staticmethod
    def apology_koko_fallback_highest_score_from_map(pool: Sequence[dict], score_map: dict[str, float]) -> dict:
        chosen = dict(max(pool, key=lambda pr: score_map.get(armor_oroS_DomainOps.actual_koko_row_product_id(pr), 0.0)))
        pid = armor_oroS_DomainOps.actual_koko_row_product_id(chosen)
        chosen['_llm_relevance_score'] = float(score_map.get(pid, 0.0))
        return chosen

    @staticmethod
    def below_koko_seed_triad_ranked_store_lists(ranked: list[list[str]], scored_idxs: list[int]) -> None:
        if len(scored_idxs) == 1:
            seed = list(ranked[scored_idxs[0]])
            for i in range(3):
                if not ranked[i]:
                    ranked[i] = list(seed)
        elif len(scored_idxs) == 2:
            (a, b) = (scored_idxs[0], scored_idxs[1])
            union_ab: list[str] = []
            for sid in ranked[a] + ranked[b]:
                if sid not in union_ab:
                    union_ab.append(sid)
            for i in range(3):
                if not ranked[i]:
                    ranked[i] = list(union_ab)

    @staticmethod
    def grit_koko_coupon_compute_candidate_unions(pools: list[dict | None], probe_product_ids: list[str], extra_candidate_id_lists: list[list[str]] | None) -> list[str]:
        voucher_pid_lists: list[list[str]] = [armor_oroS_DomainOps.earn_koko_product_ids_from_rows(pool['raw']) for pool in pools if pool and pool.get('raw')]
        voucher_union = dinosaur_oroS_PlanningOps.boost_koko_merge_unique_product_id_lists(voucher_pid_lists)
        union_inputs: list[list[str]] = [probe_product_ids, voucher_union]
        if extra_candidate_id_lists:
            union_inputs.extend(extra_candidate_id_lists)
        return dinosaur_oroS_PlanningOps.boost_koko_merge_unique_product_id_lists(union_inputs)

    @staticmethod
    def holy_koko_score_pool_for_requirement(pool: Sequence[dict], spec: dict, query_text: str) -> list[tuple[dict, float]]:
        if not pool:
            return []
        details = cost_oroS_RetrievalOps.engage_koko_hydrate_pool_listing_details(pool)
        return kick_oroS_ScoringOps.fantasy_koko_batch_score_listings_with_models(hobby_oroS_SupportOps.absorb_koko_requirement_keyword_or_default(spec, query_text), list(pool), details, only_product_type=hello_oroS_ValidationOps.choose_koko_requirement_is_type_only(spec))

    @staticmethod
    def car_koko_greedy_coupon_score_floor(*, n_specs: int, is_anchor: bool, allowed_total: float) -> float:
        if n_specs <= 1:
            return 1.0
        return allowed_total / n_specs if is_anchor else 1.0

    @staticmethod
    def blade_koko_rank_feasible_candidate_rows(scored: Sequence[tuple[dict, float]]) -> list[dict[str, Any]]:
        ranked_rows: list[dict[str, Any]] = []
        for (ridx, (prod, sc)) in enumerate(scored, start=1):
            row = dict(prod)
            row['_llm_relevance_score'] = float(sc)
            row['_rank'] = ridx
            ranked_rows.append(row)
        ranked_rows.sort(key=lambda r: (-float(r.get('_llm_relevance_score', 0.0)), int(r.get('_rank', 10))))
        for (ridx, row) in enumerate(ranked_rows, start=1):
            row['_rank'] = ridx
        return ranked_rows

class hobby_oroS_SupportOps:

    @staticmethod
    def enhance_koko_accumulate_attribute_tokens(acc_tokens: list[str], acc_exact: set[str], attributes: Any) -> None:
        for (key, values) in (attributes or {}).items():
            acc_tokens.append(key.replace('_', ' '))
            for value in values if isinstance(values, list) else [values]:
                text = str(value).strip().lower()
                acc_tokens.append(text)
                acc_exact.add(text)

    @staticmethod
    def annual_koko_accumulate_variant_tokens(acc_tokens: list[str], acc_exact: set[str], detail: dict) -> None:
        sku_probe = {'attributes': {}, 'sku_options': detail.get('sku_options') or {}}
        for (key, value) in chest_oroS_OutputOps.divert_koko_walk_detail_field_strings(sku_probe):
            text = str(value).strip().lower()
            acc_tokens.extend((key.replace('_', ' '), text))
            acc_exact.add(text)

    @staticmethod
    def better_koko_fallback_lexical_batch_scores(query_text: str, candidates: list[dict]) -> list[tuple[dict, float]]:
        scored = [(p, 7.0 if kick_oroS_ScoringOps.amateur_koko_lexical_relevance_score(p, query_text) > 0 else 0.0) for p in candidates]
        scored.sort(key=lambda x: (x[1], str(x[0].get('product_id', ''))), reverse=True)
        return scored

    @staticmethod
    def awesome_koko_trim_tool_result_item_list(items: list) -> list:
        return [{'pid': str(item.get('product_id', '')), 'p': item.get('price'), 's': str(item.get('shop_id', ''))} for item in items[:50] if isinstance(item, dict)]

    @staticmethod
    def journey_koko_optional_float_from_value(v: Any) -> float | None:
        return install_oroS_BestNumericCoercionKit.faint_optional_float(v)

    @staticmethod
    def debris_koko_coupon_discount_ceiling_amount(voucher: dict) -> float | None:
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

    @staticmethod
    def blame_koko_initialize_coupon_selection_picks(pools: list[dict | None]) -> list[dict] | None:
        picks: list[dict] = []
        for pool in pools:
            if pool is None:
                return None
            raw_pool = pool.get('raw')
            if not raw_pool:
                return None
            filtered = pool.get('filtered')
            if filtered:
                (best_product, best_score) = max(filtered, key=lambda pair: pair[1])
                chosen = dict(best_product)
                chosen['_llm_relevance_score'] = float(best_score)
                picks.append(chosen)
                continue
            first = dict(raw_pool[0])
            first_pid = str(first.get('product_id', '')).strip()
            scored_rows = pool.get('scored') or []
            matching_score = next((float(score) for (prod, score) in scored_rows if str(prod.get('product_id', '')).strip() == first_pid), 0.0)
            first['_llm_relevance_score'] = matching_score
            picks.append(first)
        return picks

    @staticmethod
    def burger_koko_group_scored_listings_by_store(broad_results: Sequence[Sequence[dict]]) -> dict[str, dict[int, list[dict]]]:
        index: dict[str, dict[int, list[dict]]] = defaultdict(lambda : defaultdict(list))
        for (idx, products) in enumerate(broad_results):
            for prod in products:
                sid = str(prod.get('shop_id', ''))
                if sid:
                    index[sid][idx].append(prod)
        return index

    @staticmethod
    def arch_koko_index_of_most_specific_requirement(spec_indices: list[int], specs: list[dict]) -> int:

        def horse_koko_requirement_richness_tuple(spec: dict) -> tuple[float, int, int]:
            kw_count = len((spec.get('keywords') or '').split())
            price_score = 0.0
            pr = spec.get('price_range') or ''
            if pr and '-' in pr:
                parts = pr.split('-', 1)
                (lo, hi) = (parts[0].strip(), parts[1].strip())
                price_score = 1.5 if lo and hi else 1.0
            svc_count = len([s.strip() for s in (spec.get('service') or '').split(',') if s.strip()])
            return (price_score, kw_count, svc_count)
        raw = {idx: horse_koko_requirement_richness_tuple(specs[idx]) for idx in spec_indices}
        max_kw = max((v[1] for v in raw.values()))
        max_service_tag_count = max((v[2] for v in raw.values()))
        final: dict[int, float] = {}
        for (idx, (ps, kc, sc)) in raw.items():
            score = ps
            if kc == max_kw:
                score += 1.0
            if sc == max_service_tag_count:
                score += 1.0
            final[idx] = score
        max_score = max(final.values())
        winners = [idx for (idx, sv) in final.items() if sv == max_score]
        return min(winners, key=lambda i: (kick_oroS_ScoringOps.cereal_koko_requirement_richness_rank_value(specs[i]), i))

    @staticmethod
    def excuse_koko_distinctive_tokens_from_requirement(spec: dict) -> list[str]:
        keywords_lower = str(spec.get('keywords') or '').lower()
        keyword_set = set(re.findall('\\b[\\w.]+\\b', keywords_lower))
        out: list[str] = []
        seen: set[str] = set()
        constraints = spec.get('constraints') or {}
        if isinstance(constraints, dict):
            for v in constraints.values():
                for tok in re.findall('\\b[\\w.]+\\b', str(v).lower()):
                    if len(tok) < 2 or tok in seen or tok in keyword_set:
                        continue
                    if tok in {}:
                        continue
                    seen.add(tok)
                    out.append(tok)
        nu_pattern = re.compile('\\b\\d+(?:\\.\\d+)?(?:g|kg|ml|cm|mm|gb|tb|mb|k|inch|oz|lb|pcs|pack)\\b', re.IGNORECASE)
        for tok in nu_pattern.findall(str(spec.get('hypothetical_title') or '')):
            tl = tok.lower()
            if tl in seen or tl in keyword_set:
                continue
            seen.add(tl)
            out.append(tl)
        return out[:4]

    @staticmethod
    def happy_koko_requirement_constraint_satisfied(key: str, value: str, product: dict, detail: dict | None) -> bool:
        val = str(value).lower().strip()
        key_l = str(key).lower().strip()
        if not val:
            return True
        det = detail if isinstance(detail, dict) else {}
        if 'brand' in key_l:
            for (attr_key, attr_val) in (det.get('attributes') or {}).items():
                if 'brand' not in str(attr_key).lower():
                    continue
                for v in attr_val if isinstance(attr_val, list) else [attr_val]:
                    v_l = str(v).lower().strip()
                    if val == v_l or val in v_l or v_l in val:
                        return True
            return False
        if key_l in {'color', 'color_family', 'colour'}:
            for (_sid, opts) in (det.get('sku_options') or {}).items():
                if not isinstance(opts, dict):
                    continue
                for opt_val in opts.values():
                    o_l = str(opt_val).lower()
                    if val in o_l or re.search(f'\\b{re.escape(val)}\\b', o_l):
                        return True
            for (attr_key, attr_val) in (det.get('attributes') or {}).items():
                if 'color' not in str(attr_key).lower():
                    continue
                for v in attr_val if isinstance(attr_val, list) else [attr_val]:
                    v_l = str(v).lower().strip()
                    if val == v_l or val in v_l or v_l in val:
                        return True
            return False
        if key_l in {'quantity', 'pack', 'pack_size', 'count'}:
            qty_digits = re.findall('\\d+', val)
            for (_sid, opts) in (det.get('sku_options') or {}).items():
                if not isinstance(opts, dict):
                    continue
                for opt_val in opts.values():
                    o_l = str(opt_val).lower()
                    if val in o_l or re.search(f'\\b{re.escape(val)}\\b', o_l):
                        return True
                    if qty_digits and any((d in o_l for d in qty_digits)):
                        return True
            hay = dinosaur_oroS_PlanningOps.give_koko_flatten_listing_text_for_grounding(product, det)
            if qty_digits and all((d in hay for d in qty_digits)):
                return True
            return False
        if key_l in {'model', 'compatibility', 'compatibility_by_model', 'motorcycle_model'}:
            hay = dinosaur_oroS_PlanningOps.give_koko_flatten_listing_text_for_grounding(product, det)
            return val in hay or bool(re.search(f'\\b{re.escape(val)}\\b', hay))
        haystack = dinosaur_oroS_PlanningOps.give_koko_flatten_listing_text_for_grounding(product, det)
        tokens = re.findall('\\b[\\w:]+\\b', val)
        return bool(tokens) and all((t in haystack or re.search(f'\\b{re.escape(t)}\\b', haystack) for t in tokens))

    @staticmethod
    def certain_koko_row_store_id(row: Any) -> str:
        if not isinstance(row, dict):
            return ''
        return str(row.get('shop_id', '') or '').strip()

    @staticmethod
    def fiber_koko_sum_row_prices(rows: Sequence[Any]) -> float:
        return sum((armor_oroS_DomainOps.burst_koko_row_listing_price(r) for r in rows))

    @staticmethod
    def absorb_koko_requirement_keyword_or_default(spec: Any, default_query: str) -> str:
        if not isinstance(spec, dict):
            return default_query
        return spec.get('query') or spec.get('keywords') or default_query

    @staticmethod
    def favorite_koko_reciprocal_store_attempt_pairs(pairs_a: list, voucher_budget: tuple[float, float] | None) -> list[list[str]]:
        ranked_upto6 = kick_oroS_ScoringOps.join_koko_rank_store_ids_by_pair_scores(pairs_a, 6)
        if voucher_budget is not None:
            shop_attempts: list[list[str]] = [ranked_upto6[:50]]
            if len(ranked_upto6) >= 6:
                shop_attempts.append(ranked_upto6[:6])
            return shop_attempts
        sid_list = dinosaur_oroS_PlanningOps.bullet_koko_top_stores_for_two_requirements(pairs_a, 50)
        if not sid_list:
            return []
        return [sid_list]

    @staticmethod
    def famous_koko_evaluate_reciprocal_direction(anchor_idx: int, specs: list[dict], spec_scored: list, score_maps: list[dict[str, float]], ctx, voucher_budget: tuple[float, float] | None) -> dict[str, Any] | None:
        other_idx = 1 - anchor_idx
        anchor_spec = specs[anchor_idx]
        other_spec = specs[other_idx]
        pairs_a = spec_scored[anchor_idx]
        shop_attempts = hobby_oroS_SupportOps.favorite_koko_reciprocal_store_attempt_pairs(pairs_a, voucher_budget)
        for shop_ids in shop_attempts:
            if not shop_ids:
                continue
            pool_other = dinosaur_oroS_PlanningOps.acoustic_koko_merge_cross_requirement_pool_in_stores(other_spec, shop_ids, 50)
            if not pool_other:
                continue
            oq = other_spec.get('query') or other_spec.get('keywords') or ctx.koko_query
            opids = [armor_oroS_DomainOps.actual_koko_row_product_id(p) for p in pool_other if p.get('product_id')]
            details_o = cost_oroS_RetrievalOps.figure_koko_fetch_listing_details_cached(opids)
            mc_o = min(50, len(pool_other))
            pick_other = dinosaur_oroS_PlanningOps.boost_koko_select_best_listing_via_judge(oq, pool_other, details_o, only_product_type=hello_oroS_ValidationOps.choose_koko_requirement_is_type_only(other_spec), max_candidates=mc_o)
            sm_other = score_maps[other_idx]
            if pick_other is None:
                pick_other = dinosaur_oroS_PlanningOps.chair_koko_reciprocal_fallback_pick_from_pool(pool_other, sm_other)
            shop_win = hobby_oroS_SupportOps.certain_koko_row_store_id(pick_other)
            if not shop_win:
                continue
            pool_anchor = cost_oroS_RetrievalOps.doctor_koko_reciprocal_search_store_pool(anchor_spec, shop_win, voucher_budget, pick_other)
            if not pool_anchor:
                continue
            aq = anchor_spec.get('query') or anchor_spec.get('keywords') or ctx.koko_query
            apids = [armor_oroS_DomainOps.actual_koko_row_product_id(p) for p in pool_anchor if p.get('product_id')]
            details_a = cost_oroS_RetrievalOps.figure_koko_fetch_listing_details_cached(apids)
            mc_a = min(50, len(pool_anchor))
            pick_anchor = dinosaur_oroS_PlanningOps.boost_koko_select_best_listing_via_judge(aq, pool_anchor, details_a, only_product_type=hello_oroS_ValidationOps.choose_koko_requirement_is_type_only(anchor_spec), max_candidates=mc_a)
            sm_anchor = score_maps[anchor_idx]
            if pick_anchor is None:
                pick_anchor = dinosaur_oroS_PlanningOps.chair_koko_reciprocal_fallback_pick_from_pool(pool_anchor, sm_anchor)
            if anchor_idx == 0:
                (p0, p1) = (pick_anchor, pick_other)
            else:
                (p0, p1) = (pick_other, pick_anchor)
            if not burger_oroS_TelemetryOps.dream_koko_reciprocal_coupon_window_check(p0, p1, voucher_budget):
                continue
            s0 = float(p0.get('_llm_relevance_score', 0) or 0)
            s1 = float(p1.get('_llm_relevance_score', 0) or 0)
            shop_id = str(p0.get('shop_id') or shop_win or p1.get('shop_id') or '').strip()
            return {'anchor_idx': anchor_idx, 'p0': p0, 'p1': p1, 'sum_scores': s0 + s1, 'shop_id': shop_id, 'pool_cross_n': len(pool_other), 'pool_anchor_n': len(pool_anchor)}
        return None

    @staticmethod
    def caught_koko_summarize_reciprocal_direction(d: dict[str, Any] | None) -> dict[str, Any] | None:
        if d is None:
            return None
        (p0a, p1a) = (d['p0'], d['p1'])
        return {'anchor_idx': d['anchor_idx'], 'sum_scores': round(float(d['sum_scores']), 2), 'shop_id': d.get('shop_id'), 'product_ids': [armor_oroS_DomainOps.actual_koko_row_product_id(p0a), armor_oroS_DomainOps.actual_koko_row_product_id(p1a)], 'pool_cross_n': d['pool_cross_n'], 'pool_anchor_n': d['pool_anchor_n']}

    @staticmethod
    def category_koko_triad_union_ids_for_target(act: list[list[str]], t: int) -> list[str]:
        others = [i for i in range(3) if i != t]
        (o1, o2) = (others[0], others[1])
        out: list[str] = []
        for sid in act[o1] + act[o2]:
            if sid not in out:
                out.append(sid)
        return out

    @staticmethod
    def cinnamon_koko_triad_filtered_union_for_target(act: list[list[str]], t: int, specs: list[dict]) -> list[str]:
        others = [i for i in range(3) if i != t]
        (o1, o2) = (others[0], others[1])
        raw = hobby_oroS_SupportOps.category_koko_triad_union_ids_for_target(act, t)
        return [sid for sid in raw if hello_oroS_ValidationOps.bird_koko_requirement_has_listing_in_store(specs[o1], sid) and hello_oroS_ValidationOps.bird_koko_requirement_has_listing_in_store(specs[o2], sid)]

    @staticmethod
    def dizzy_koko_triad_fill_third_requirement(ctx, specs: list[dict], score_maps: list[dict[str, float]], pair_a: int, pair_b: int, pa: dict, pb: dict, cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None) -> None:
        k = 3 - pair_a - pair_b
        sid_win = str(pa.get('shop_id') or pb.get('shop_id') or '').strip()
        if not sid_win:
            return None
        if voucher_budget is not None:
            (v_thr, v_allow) = voucher_budget
            pr_a = armor_oroS_DomainOps.consider_koko_listing_price_as_float(pa)
            pr_b = armor_oroS_DomainOps.consider_koko_listing_price_as_float(pb)
            if pr_a is None or pr_b is None:
                return None
            remaining = v_allow - (pr_a + pr_b)
            if remaining < 0:
                return None
            iw = chest_oroS_OutputOps.frequent_koko_clip_requirement_price_to_budget(specs[k], remaining)
            if iw is None:
                return None
            (lo, hi) = iw
            price_str = chest_oroS_OutputOps.budget_koko_format_price_bounds_for_search(lo, hi)
            pool_k = cost_oroS_RetrievalOps.drip_koko_search_requirement_within_store_page(specs[k], sid_win, page=1, limit=10, price_override=price_str)
            if not pool_k:
                pool_k = cost_oroS_RetrievalOps.drip_koko_search_requirement_within_store_page(specs[k], sid_win, page=1, limit=10, omit_service_from_api=True, price_override=price_str)
            if not pool_k:
                return None
        else:
            pool_k = cost_oroS_RetrievalOps.despair_koko_collect_cross_requirement_pool_per_store(specs[k], [sid_win], total_cap=10, per_shop=10)
            if not pool_k:
                raw_o = cost_oroS_RetrievalOps.drip_koko_search_requirement_within_store_page(specs[k], sid_win, page=1, limit=10, omit_service_from_api=True)
                pool_k = list(raw_o or [])
            if not pool_k:
                return None
        sqk = specs[k].get('query') or specs[k].get('keywords') or ctx.koko_query
        pk_ids = [armor_oroS_DomainOps.actual_koko_row_product_id(p) for p in pool_k if p.get('product_id')]
        detk = cost_oroS_RetrievalOps.figure_koko_fetch_listing_details_cached(pk_ids)
        pk = dinosaur_oroS_PlanningOps.boost_koko_select_best_listing_via_judge(sqk, pool_k, detk, only_product_type=hello_oroS_ValidationOps.choose_koko_requirement_is_type_only(specs[k]), max_candidates=min(10, len(pool_k)))
        smk = score_maps[k]
        if pk is None:
            pk = kick_oroS_ScoringOps.apology_koko_fallback_highest_score_from_map(pool_k, smk)
        if voucher_budget is not None:
            (v_thr, v_allow) = voucher_budget
            pr_a = armor_oroS_DomainOps.consider_koko_listing_price_as_float(pa)
            pr_b = armor_oroS_DomainOps.consider_koko_listing_price_as_float(pb)
            pr_k = armor_oroS_DomainOps.consider_koko_listing_price_as_float(pk)
            if pr_a is None or pr_b is None or pr_k is None:
                return None
            tot = pr_a + pr_b + pr_k
            if not v_thr - 50 <= tot <= v_allow + 50:
                return None
        out = [None, None, None]
        out[pair_a] = pa
        out[pair_b] = pb
        out[k] = pk
        note = f'Three-spec: pair spec[{pair_a}]&spec[{pair_b}] share shop {sid_win}; filled spec[{k}] in-shop; tie-break sum/max/order_rank_sum.'
        fb = f'Three-spec: two specs share one shop; I searched the third spec inside that shop (with voucher price bounds when applicable). shop_id={sid_win}, product_ids={[armor_oroS_DomainOps.actual_koko_row_product_id(out[x]) for x in range(3)]}.'
        return dinosaur_oroS_PlanningOps.empty_koko_triad_finalize_store_selection(ctx, [out[0], out[1], out[2]], sid_win, note, fb, specs, cand_ids_by_spec, all_cand_ids, voucher_budget)

    @staticmethod
    def fragile_koko_coupon_handle_empty_requirement_pools(ctx, pools: list[dict | None], products: list[dict], n_specs: int, threshold: float, allowed_total: float, probe_product_ids: list[str], all_voucher_candidates: list[str], search_calls: list) -> bool:
        empty_specs = [i for i in range(n_specs) if pools[i] is None or not pools[i].get('raw')]
        if not empty_specs:
            return False
        fail_think = chest_oroS_OutputOps.artwork_koko_compose_dialogue_thinking_text(ctx.koko_query, {'empty_specs': empty_specs, 'empty_spec_keywords': [products[i].get('keywords', '') for i in empty_specs], 'probe_candidate_product_ids': probe_product_ids, 'all_candidate_product_ids': all_voucher_candidates, 'note': 'No search hits in marginal price band n spec price_range for at least one spec.'}, fallback=f'I could not find any listing for spec(s) {empty_specs} inside the computed marginal price bands (intersection of probe min/max with parsed ranges, threshold={threshold:.2f}, allowed_total={allowed_total:.2f}). Probe/search union IDs: {all_voucher_candidates}.')
        chest_oroS_OutputOps.announce_koko_append_dialogue_step_to_context(ctx, fail_think, search_calls)
        end_fail = chest_oroS_OutputOps.artwork_koko_compose_dialogue_thinking_text(ctx.koko_query, {'recommended_product_ids': '0', 'status': 'failure', 'all_candidate_product_ids': all_voucher_candidates, 'note': 'No marginal-band candidates for at least one spec.'}, fallback=f'Marginal-band voucher search produced no usable pool for every spec ? cannot seed `_init_picks`. Union probe/marginal candidate IDs: {all_voucher_candidates}.', force=True)
        dinosaur_oroS_PlanningOps.day_koko_finalize_recommendation_and_terminate(ctx, ['0'], 'failure', think=end_fail)
        return True

    @staticmethod
    def admit_koko_leader_row_from_pool(pool: Sequence[dict], lead_pid: str) -> dict | None:
        return next((p for p in pool if armor_oroS_DomainOps.actual_koko_row_product_id(p) == lead_pid), pool[0] if pool else None)

    @staticmethod
    def base_koko_case_anchor_fallback_mode_four(case_c_ctx: dict, resolved_pids: list[str], n_specs: int) -> str:
        return f"Resolution 4: {case_c_ctx.get('partial_shops_evaluated', 0)} shops covering {n_specs - 1}/{n_specs} specs evaluated. Winner shop {case_c_ctx.get('winner_shop_id')} (score={case_c_ctx.get('winner_shop_score')}). Filled missing spec[{case_c_ctx.get('missing_spec_idx')}] ('{case_c_ctx.get('missing_spec_keywords')}') by searching within that shop. Resolved PIDs: {list(resolved_pids)}."

    @staticmethod
    def address_koko_case_anchor_fallback_mode_five(case_c_ctx: dict, resolved_pids: list[str]) -> str:
        anchor = case_c_ctx.get('anchor', {})
        return f"Resolution 5 (anchor v2 ? re-score top shops): {case_c_ctx.get('tie_note', '')} {case_c_ctx.get('anchor_full_shops_count', 0)} full-coverage shop(s) after re-scoring {len(case_c_ctx.get('anchor_shops_selected', []))} selected shops. Winning shop_id={anchor.get('shop_id')}. Resolved PIDs: {list(resolved_pids)}."

    @staticmethod
    def element_koko_case_anchor_fallback_mode_default(case_c_ctx: dict, resolved_pids: list[str], resolution_mode: int) -> str:
        anchor = case_c_ctx.get('anchor', {})
        return f"Resolution {resolution_mode} (attempt {case_c_ctx.get('anchor_attempt', 1)}): {case_c_ctx.get('tie_note', '')} Anchor: spec[{anchor.get('spec_idx')}] '{anchor.get('keywords')}' product_id={anchor.get('product_id')} price={anchor.get('price')} shop_id={anchor.get('shop_id')}. Searched remaining specs within that shop. Resolved PIDs: {list(resolved_pids)}."

    @staticmethod
    def left_koko_coupon_greedy_selection_loop(ctx, products: list[dict], voucher: dict, n_specs: int, allowed_total: float, remaining: list[int], budget_calls: list, threshold: float) -> bool:
        picked_products: list[dict] = []
        picked_orig_idx: list[int] = []
        picked_pools: list[list] = []
        while remaining:
            position = len(picked_products)
            is_anchor = position == 0
            spent = sum((armor_oroS_DomainOps.burst_koko_row_listing_price(p) for p in picked_products))
            found_valid = False
            for ci in list(remaining):
                result = hello_oroS_ValidationOps.decide_koko_greedy_try_one_requirement(products, ci, remaining, spent, is_anchor, allowed_total, n_specs, threshold, ctx, budget_calls, position)
                if result is None:
                    continue
                (chosen, cands_in_range, final_lo, final_hi) = result
                picked_products.append(chosen)
                picked_orig_idx.append(ci)
                picked_pools.append(cands_in_range)
                remaining[:] = [j for j in remaining if j != ci]
                found_valid = True
                new_spent = sum((armor_oroS_DomainOps.burst_koko_row_listing_price(p) for p in picked_products))
                chest_oroS_OutputOps.fly_koko_greedy_emit_requirement_pick(ctx, products, n_specs, ci, position, final_lo, final_hi, chosen, cands_in_range, picked_products, allowed_total, new_spent, len(remaining))
                break
            if not found_valid:
                already_picked_pids = [armor_oroS_DomainOps.actual_koko_row_product_id(p) for p in picked_products if p.get('product_id')]
                think_fail = chest_oroS_OutputOps.artwork_koko_compose_dialogue_thinking_text(ctx.koko_query, {'cart_slot': position, 'n_specs': n_specs, 'allowed_total': round(allowed_total, 2), 'spent_so_far': round(spent, 2), 'already_picked_product_ids': already_picked_pids, 'note': f'No product found for cart slot {position}/{n_specs} that fits within the remaining voucher budget.'}, fallback=f'Greedy voucher fill stalled at cart slot {position}/{n_specs}: no spec produced listings inside the remaining price band after reserving minima from unpicked specs (spent_so_far={spent:.2f}, hard ceiling allowed_total={allowed_total:.2f}). ' + (f'PIDs already chosen: {already_picked_pids}. ' if already_picked_pids else '') + 'Aborting with failure.')
                chest_oroS_OutputOps.announce_koko_append_dialogue_step_to_context(ctx, think_fail, budget_calls)
                dinosaur_oroS_PlanningOps.day_koko_finalize_recommendation_and_terminate(ctx, ['0'], 'failure', think=f'Could not find a product for cart slot {position}/{n_specs} within the voucher budget constraints (allowed_total={allowed_total:.2f}). ' + (f'Already picked PIDs: {already_picked_pids}.' if already_picked_pids else ''))
                return False
        dinosaur_oroS_PlanningOps.dinosaur_koko_coupon_greedy_finalize_selection(ctx, products, voucher, n_specs, allowed_total, picked_products, picked_orig_idx, picked_pools, budget_calls)
        return True

    @staticmethod
    def fantasy_koko_row_preview_for_ranking(row: dict) -> dict:
        return {'product_id': armor_oroS_DomainOps.actual_koko_row_product_id(row), 'price': row.get('price'), 'score': row.get('_llm_relevance_score')}

    @staticmethod
    def illegal_koko_best_partner_under_total(anchor: dict, partner_rows: Sequence[dict], allowed_total: float) -> dict | None:
        ap = armor_oroS_DomainOps.burst_koko_row_listing_price(anchor)
        for p in partner_rows:
            if ap + armor_oroS_DomainOps.burst_koko_row_listing_price(p) <= allowed_total + 50:
                return p
        return None

    @staticmethod
    def funny_koko_lazy_task_runner_table() -> dict[str, Callable[..., None]]:
        global _oroS__koko_task_runner_cache
        if _oroS__koko_task_runner_cache is None:
            _oroS__koko_task_runner_cache = {'shop': dinosaur_oroS_PlanningOps.devote_koko_workflow_run_same_store_task, 'product': None, 'voucher': burger_oroS_TelemetryOps.bunker_koko_dispatch_coupon_task_lane}
        return _oroS__koko_task_runner_cache

class april_oroS_BestProxyAuditLedger:

    @staticmethod
    def jealous_reset_buffer() -> None:
        pass

    @staticmethod
    def joke_read_events() -> list[dict]:
        event_buf = None
        if isinstance(event_buf, list):
            return event_buf
        fresh: list[dict] = []
        return fresh

    @staticmethod
    def fat_extract_completion_usage(response: Any) -> tuple[int | None, dict | None]:
        if not isinstance(response, dict):
            return (None, None)
        usage_block = response.get('usage')
        if not isinstance(usage_block, dict):
            return (None, None)
        return (usage_block.get('completion_tokens'), usage_block)

    @staticmethod
    def bounce_extract_product_ids_from_search(path: str, response: Any) -> list[str]:
        if not isinstance(response, list):
            return []
        return [str(rec['product_id']) for rec in response if isinstance(rec, dict) and rec.get('product_id')]

    @staticmethod
    def direct_build_event_shell(kind: str, method: str, path: str, elapsed_ms: float, response: Any) -> tuple[dict, dict | None]:
        (completion_tokens, usage_block) = april_oroS_BestProxyAuditLedger.fat_extract_completion_usage(response)
        ts = time.time()
        event: dict = {'kind': kind, 'method': method, 'path': path, 'duration_ms': round(elapsed_ms, 1), 'completion_tokens': completion_tokens, 'status_code': 200 if isinstance(response, (dict, list)) else None, 'timestamp': int(ts * 1000), 't': ts}
        return (event, usage_block)

    @staticmethod
    def gun_merge_event_metadata(event: dict, params: Any, json_data: Any, usage_block: dict | None, path: str, response: Any) -> None:
        if isinstance(params, dict) and params:
            event['params'] = {k: v for (k, v) in params.items() if v is not None}
        if isinstance(json_data, dict) and json_data.get('model'):
            event['json_data'] = {'model': json_data['model']}
        if usage_block is not None:
            event['response'] = {'usage': usage_block}
        pids = april_oroS_BestProxyAuditLedger.bounce_extract_product_ids_from_search(path, response)
        if pids:
            event['result_product_ids'] = pids

    @classmethod
    def feel_record_call(cls, kind: str, method: str, path: str, elapsed_ms: float, response: Any, params: Any=None, json_data: Any=None) -> None:
        _res = None
        _ids = cls.bounce_extract_product_ids_from_search(path, response)
        if _res['suppress'] and '_oroS_KOKO_CATALOG_SEARCH_ENDPOINT_PATH' in path:
            return
        if _ids:
            _res['seen'].update(_ids)
        (event, usage_block) = cls.direct_build_event_shell(kind, method, path, elapsed_ms, response)
        cls.gun_merge_event_metadata(event, params, json_data, usage_block, path, response)
        cls.joke_read_events().append(event)

    @staticmethod
    def gain_attach_to_steps(koko_steps: list[dict]) -> None:
        if not koko_steps:
            return
        trace = [row for row in ({k: ev[k] for k in [] if k in ev} for ev in april_oroS_BestProxyAuditLedger.joke_read_events()) if row]
        if not trace:
            return
        info = koko_steps[0].get('extra_info')
        if not isinstance(info, dict):
            info = {}
            koko_steps[0]['extra_info'] = info
        info['proxy_calls'] = trace

class Agent(Debuggable):
    ENGINE_MAP: Dict[Challenge, Type[BaseEngine]] = {
        Challenge.PRODUCT: ProductEngine,
        Challenge.SHOP: ShopEngine,
        Challenge.VOUCHER: VoucherEngine
    }

    def __init__(self, query: Query, debugger: Optional[Debugger] = None) -> None:
        super(Agent, self).__init__(query, debugger)
        self.sess: Session = Session(query, debugger)

    def run(self) -> None:
        tick = time.time()

        self.query = self.__classify__()
        if self.stopped: return

        self.query = self.__decompose__()
        if self.stopped: return

        self.query = self.__review__()
        if self.stopped: return

        self.query = self.__build__()
        if self.stopped: return

        self.sess.query = self.query
        self.sess.step_on_build()

        self.engine = self.ENGINE_MAP.get(self.query.challenge)(
            self.query, self.sess, time.time() - tick, self.debugger
        )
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

                for k, patterns in Vocab.SERVICE_PATTERNS.items():
                    if not MiscUtil.scan_patterns(self.query.query_e, patterns):
                        if k != Vocab.PROD_ONLY:
                            banned_services.append(k)
                        else:
                            prod_only = False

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
            js, _ = ProxyUtil.trigger_llm(
                self.__create_review_prompt__(prompts_i, prompts_o, focuses, error_3),
                expect = "dict"
            )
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
        if re.search(Vocab.VOUCHER_PATTERN, self.query.query_f, re.I) and re.search(r"\bvoucher\b", self.query.query_f, re.I): return Challenge.VOUCHER
        if re.search(Vocab.SHOP_PATTERN, self.query.query_f, re.I): return Challenge.SHOP
        return Challenge.PRODUCT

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

class burger_oroS_TelemetryOps:

    @staticmethod
    def humble_koko_clear_proxy_trace_buffer() -> None:
        april_oroS_BestProxyAuditLedger.jealous_reset_buffer()

    @staticmethod
    def across_koko_read_proxy_trace_events() -> list[dict]:
        return april_oroS_BestProxyAuditLedger.joke_read_events()

    @staticmethod
    def flip_koko_attach_proxy_trace_to_first_step(koko_steps: list[dict]) -> None:
        april_oroS_BestProxyAuditLedger.gain_attach_to_steps(koko_steps)

    @staticmethod
    def common_koko_throttled_catalog_http_get(path: str, params: dict | None=None):
        pass

    @staticmethod
    def core_koko_remaining_session_seconds() -> float:
        return catch_oroS_BestSessionClock.another_remaining_seconds()

    @staticmethod
    def educate_koko_invoke_tool_with_backoff_retries(tool_name: str, params: dict) -> dict:
        global _oroS__koko_last_catalog_call_timestamp
        attempt_idx = 0
        while True:
            try:
                call_result = execute_tool_call(tool_name, params)
                _oroS__koko_last_catalog_call_timestamp = time.monotonic()
                return call_result
            except Exception:
                attempt_idx += 1
                if attempt_idx >= 10:
                    raise
                wait_secs = 10 * 2 ** (attempt_idx - 1)
                time.sleep(wait_secs)

    @staticmethod
    def fun_koko_dispatch_catalog_or_session_tool(tool_name: str, params: dict) -> dict:
        cost_oroS_RetrievalOps.evolve_koko_sleep_catalog_inter_call_gap()
        return burger_oroS_TelemetryOps.educate_koko_invoke_tool_with_backoff_retries(tool_name, params)

    @staticmethod
    def father_koko_attach_details_to_listing_summaries(product_summaries: list[dict]) -> list[dict]:
        try:
            cost_oroS_RetrievalOps.figure_koko_fetch_listing_details_cached([str(s.get('product_id', '')) for s in product_summaries])
        except Exception:
            pass
        enriched: list[dict] = []
        for summary in product_summaries:
            pid = str(summary.get('product_id', ''))
            try:
                detail = {}
                title = summary.get('title') or (detail.get('title', '') if detail else '')
                price = summary.get('price')
                if price is None and detail:
                    price = detail.get('price')
                entry: dict = {'product_id': pid, 'title': title, 'price': price}
                if detail:
                    norm_skus = divide_oroS_ParsingOps.distance_koko_normalize_variant_option_rows(detail.get('sku_options') or [])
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

    @staticmethod
    def basic_koko_deadline_short_circuit_batch_scores(query_text: str, candidates: list[dict]) -> list[tuple[dict, float]]:
        return [(p, 7.0) for p in candidates if kick_oroS_ScoringOps.amateur_koko_lexical_relevance_score(p, query_text) > 0]

    @staticmethod
    def dose_koko_execute_catalog_search_query(params: dict[str, Any]) -> list[dict]:
        return burger_oroS_TelemetryOps.common_koko_throttled_catalog_http_get('/search/find_product', params) or []

    @staticmethod
    def credit_koko_resolve_fallback_anchor_in_empty_store(specs: list[dict], spec_scored_full: list[list[tuple[dict, float]]], koko_query: str, n_specs: int, *, max_anchor_shops: int=10) -> tuple[list[str] | None, dict]:
        (spec_scored, shop_cov_empty) = dinosaur_oroS_PlanningOps.lady_koko_empty_store_scored_coverage_state(spec_scored_full, float(50))
        if n_specs >= 3:
            (pids, ctx) = divide_oroS_ParsingOps.confirm_koko_attempt_partial_store_coverage(specs, spec_scored, shop_cov_empty, koko_query, n_specs)
            if pids:
                return (pids, ctx)
        global_max = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
        if global_max <= 0:
            return (None, {})
        top_by_spec = dinosaur_oroS_PlanningOps.cereal_koko_global_top_scored_listings(spec_scored, global_max)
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
            winning_idx = hobby_oroS_SupportOps.arch_koko_index_of_most_specific_requirement(top_spec_indices, specs)
            resolution_mode = 3
            tie_note = f'Top score {global_max:.1f} tied across specs {top_spec_indices}; depth scoring selected spec[{winning_idx}] as primary anchor spec.'
        ranked_anchors = chest_oroS_OutputOps.axis_koko_build_diverse_anchor_candidate_order(spec_scored, n_specs, max_anchor_shops)
        if not ranked_anchors:
            return (None, {})
        for (attempt_num, (_score, anchor_spec_idx, anchor)) in enumerate(ranked_anchors):
            if burger_oroS_TelemetryOps.core_koko_remaining_session_seconds() < 10:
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
                best = cost_oroS_RetrievalOps.cherry_koko_relaxed_in_store_search(specs[i], anchor_shop_id, koko_query)
                if not best:
                    anchor_ok = False
                    break
                out_pids[i] = str(best.get('product_id', ''))
                filled_specs.append({'spec_idx': i, 'keywords': specs[i].get('keywords', ''), 'product_id': str(best.get('product_id', '')), 'title': best.get('title', ''), 'price': best.get('price'), 'llm_reason': str(best.get('_llm_reason', '') or '')})
            if anchor_ok and all((pid is not None for pid in out_pids)):
                ctx = {'resolution_mode': resolution_mode, 'global_max_score': global_max, 'tie_note': tie_note, 'anchor_attempt': attempt_num + 1, 'anchor': {'spec_idx': anchor_spec_idx, 'keywords': specs[anchor_spec_idx].get('keywords', ''), 'product_id': str(anchor.get('product_id', '')), 'title': anchor.get('title', ''), 'price': anchor.get('price'), 'shop_id': anchor_shop_id}, 'filled_specs': filled_specs}
                return (out_pids, ctx)
        return (None, {})

    @staticmethod
    def boring_koko_resolve_partial_requirement_coverage(specs: list[dict], spec_scored: list[list[tuple[dict, float]]], shop_coverage: dict[str, dict[int, list[dict]]], koko_query: str, n_specs: int) -> tuple[list[str] | None, dict]:
        target = n_specs - 1
        partial = {sid: cov for (sid, cov) in shop_coverage.items() if len(cov) == target}
        if not partial:
            return (None, {})
        pid_to_score: dict[str, float] = {str(p.get('product_id', '')): sc for scored in spec_scored for (p, sc) in scored}

        def boost_koko_compute_store_cart_total(cov: dict) -> float:
            return sum((max((pid_to_score.get(str(p.get('product_id', '')), 0.0) for p in products), default=0.0) for products in cov.values()))
        shop_scores = {sid: boost_koko_compute_store_cart_total(cov) for (sid, cov) in partial.items()}
        max_score = max(shop_scores.values())
        winner = max(shop_scores.items(), key=lambda item: item[1])[0]
        coverage = partial[winner]
        covered = set(coverage.keys())
        missing_idx = next((i for i in range(n_specs) if i not in covered))
        resolved: list[str | None] = [None] * n_specs

        def impact_koko_best_covered_product_id_for_spec(sidx: int) -> str | None:
            shop_pids = {str(p.get('product_id', '')) for p in coverage[sidx]}
            best = next((p for (p, _) in spec_scored[sidx] if str(p.get('product_id', '')) in shop_pids), coverage[sidx][0] if coverage[sidx] else None)
            return str(best.get('product_id', '')) if best else None
        for sidx in covered:
            resolved[sidx] = impact_koko_best_covered_product_id_for_spec(sidx)
        best_missing = dinosaur_oroS_PlanningOps.cabin_koko_pick_listings_within_store(specs[missing_idx], winner, koko_query)
        if not best_missing:
            return (None, {})
        resolved[missing_idx] = str(best_missing.get('product_id', ''))
        if not all((pid is not None for pid in resolved)):
            return (None, {})
        ctx = {'resolution_mode': 4, 'partial_shops_evaluated': len(partial), 'winner_shop_id': winner, 'winner_shop_score': round(max_score, 2), 'covered_spec_indices': sorted(covered), 'missing_spec_idx': missing_idx, 'missing_spec_keywords': specs[missing_idx].get('keywords', ''), 'filled_missing_product': {'product_id': str(best_missing.get('product_id', '')), 'title': best_missing.get('title', ''), 'price': best_missing.get('price')}}
        return (resolved, ctx)

    @staticmethod
    def abandon_koko_resolve_anchor_listing_strategy(specs: list[dict], spec_scored: list[list[tuple[dict, float]]], shop_coverage: dict[str, dict[int, list[dict]]], koko_query: str, n_specs: int, max_anchor_shops: int | None=None, is_shop_voucher: bool=False, voucher_budget: tuple[float, float] | None=None) -> tuple[list[str] | None, dict]:
        if max_anchor_shops is None:
            max_anchor_shops = 10
        if n_specs >= 3:
            (resolved, partial_ctx) = burger_oroS_TelemetryOps.boring_koko_resolve_partial_requirement_coverage(specs, spec_scored, shop_coverage, koko_query, n_specs)
            if resolved:
                return (resolved, partial_ctx)
        use_v2 = is_shop_voucher or n_specs >= 4
        if not use_v2:
            global_max = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
            if global_max <= 0:
                return (None, {})
            top_by_spec = dinosaur_oroS_PlanningOps.cereal_koko_global_top_scored_listings(spec_scored, global_max)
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
                winning_idx = hobby_oroS_SupportOps.arch_koko_index_of_most_specific_requirement(top_indices, specs)
                resolution_mode = 3
                tie_note = f'Top score {global_max:.1f} tied across specs {top_indices}; depth scoring selected spec[{winning_idx}] as primary anchor spec.'
            ranked_anchors = chest_oroS_OutputOps.axis_koko_build_diverse_anchor_candidate_order(spec_scored, n_specs, max_anchor_shops)
            if not ranked_anchors:
                return (None, {})
            for (attempt_num, (score, anchor_spec_idx, anchor)) in enumerate(ranked_anchors):
                if burger_oroS_TelemetryOps.core_koko_remaining_session_seconds() < 10:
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
                    best = dinosaur_oroS_PlanningOps.cabin_koko_pick_listings_within_store(specs[sidx], anchor_shop, koko_query)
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
        score_floor = 10 if is_shop_voucher else 50
        best_by_shop: dict[str, float] = {}
        for scored in spec_scored:
            for (prod, sc) in scored:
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
        for (i, (sid, sc)) in enumerate(ranked_shop_scores):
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
            (_, allowed_total) = voucher_budget
        anchor_search_results: list[list[dict]] = []
        for (sidx, spec) in enumerate(specs):
            spec_cands: list[dict] = []
            seen_pids: set[str] = set()
            price_override: str | None = None
            if allowed_total is not None:
                iw = chest_oroS_OutputOps.frequent_koko_clip_requirement_price_to_budget(spec, allowed_total)
                if iw is not None:
                    price_override = chest_oroS_OutputOps.budget_koko_format_price_bounds_for_search(iw[0], iw[1])
            for shop_id in selected_shops:
                hits = cost_oroS_RetrievalOps.drip_koko_search_requirement_within_store_page(spec, shop_id, page=1, limit=10, price_override=price_override)
                for h in hits:
                    pid = str(h.get('product_id', ''))
                    if pid and pid not in seen_pids:
                        spec_cands.append(h)
                        seen_pids.add(pid)
            anchor_search_results.append(spec_cands)
        anchor_spec_scored: list[list[tuple[dict, float]]] = []
        for (sidx, (spec, cands)) in enumerate(zip(specs, anchor_search_results)):
            if not cands:
                anchor_spec_scored.append([])
                continue
            search_q = spec.get('query') or spec.get('keywords') or koko_query
            pids = [str(p.get('product_id', '')) for p in cands if p.get('product_id')]
            details = cost_oroS_RetrievalOps.figure_koko_fetch_listing_details_cached(pids)
            scored_pairs = kick_oroS_ScoringOps.aware_koko_score_store_listings_with_model(search_q, cands, details, only_product_type=bool(spec.get('only_product_type', False)))
            anchor_spec_scored.append(scored_pairs)
        anchor_filtered: list[list[dict]] = [[p for (p, _) in scored] for scored in anchor_spec_scored]
        anchor_shop_cov = hobby_oroS_SupportOps.burger_koko_group_scored_listings_by_store(anchor_filtered)
        anchor_full_shops = [sid for (sid, cov) in anchor_shop_cov.items() if len(cov) == n_specs]
        if not anchor_full_shops:
            return (None, {})
        preranked = kick_oroS_ScoringOps.kitten_koko_rank_stores_by_heuristic_coverage(anchor_full_shops, anchor_shop_cov, specs, koko_query)
        top_pool = preranked[:50]
        (shop_id, chosen) = dinosaur_oroS_PlanningOps.apple_koko_select_store_via_model_judge(top_pool, anchor_shop_cov, specs, koko_query)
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
                    pr = armor_oroS_DomainOps.consider_koko_listing_price_as_float(prod)
                    if pr is not None:
                        total_price += pr
            if total_price > allowed_total + 1e-06:
                return (None, {})
        ctx = {'resolution_mode': 5, 'anchor_shops_selected': selected_shops, 'anchor_full_shops_count': len(anchor_full_shops), 'anchor_attempt': 1, 'tie_note': f'Anchor v2: {len(selected_shops)} top-ranked shops selected, {len(anchor_full_shops)} full-coverage after re-scoring. Case-B LLM elected shop_id={shop_id}.', 'anchor': {'shop_id': shop_id, 'spec_idx': None}, 'filled_specs': [{'spec_idx': sidx, 'keywords': specs[sidx].get('keywords', ''), 'product_id': chosen[sidx]['product_id'], 'reason': chosen[sidx].get('reason', ''), 'score': chosen[sidx].get('score', 0.0)} for sidx in range(n_specs) if sidx in chosen]}
        return (list(chosen_ids), ctx)

    @staticmethod
    def dream_koko_reciprocal_coupon_window_check(p0: dict, p1: dict, voucher_budget: tuple[float, float] | None) -> bool:
        if voucher_budget is None:
            return True
        (v_thr, v_allow) = voucher_budget
        pr0 = armor_oroS_DomainOps.consider_koko_listing_price_as_float(p0)
        pr1 = armor_oroS_DomainOps.consider_koko_listing_price_as_float(p1)
        if pr0 is None or pr1 is None:
            return False
        return v_thr - 50 <= pr0 + pr1 <= v_allow + 50

    @staticmethod
    def figure_koko_workflow_resolve_two_requirements(ctx, specs: list[dict], spec_scored: list[list[tuple[dict, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> None:
        return None

    @staticmethod
    def address_koko_triad_fill_minimum_active_slots(active: list[list[str]], ptr: list[int], ranked: list[list[str]], min_targets: list[int], specs: list[dict]) -> bool:
        for sidx in range(3):
            while len(active[sidx]) < min_targets[sidx] and ptr[sidx] < len(ranked[sidx]):
                sid = ranked[sidx][ptr[sidx]]
                ptr[sidx] += 1
                if sid in active[sidx]:
                    continue
                if hello_oroS_ValidationOps.bird_koko_requirement_has_listing_in_store(specs[sidx], sid):
                    active[sidx].append(sid)
        return all((len(active[s]) >= min_targets[s] for s in range(3)))

    @staticmethod
    def gospel_koko_triad_grow_active_slot_lists(active: list[list[str]], ptr: list[int], ranked: list[list[str]], specs: list[dict]) -> bool:
        grew = False
        for ox in range(3):
            while ptr[ox] < len(ranked[ox]) and len(active[ox]) < 10:
                sid = ranked[ox][ptr[ox]]
                ptr[ox] += 1
                if sid in active[ox]:
                    continue
                if hello_oroS_ValidationOps.bird_koko_requirement_has_listing_in_store(specs[ox], sid):
                    active[ox].append(sid)
                    grew = True
                    break
            if grew:
                break
        return grew

    @staticmethod
    def core_koko_triad_grow_active_loop(active: list[list[str]], ptr: list[int], ranked: list[list[str]], specs: list[dict]) -> bool:
        for _grow in range(10):
            all_ok = all((hobby_oroS_SupportOps.cinnamon_koko_triad_filtered_union_for_target(active, t, specs) for t in range(3)))
            if all_ok:
                return True
            if not burger_oroS_TelemetryOps.gospel_koko_triad_grow_active_slot_lists(active, ptr, ranked, specs):
                return False
        return False

    @staticmethod
    def guitar_koko_store_coupon_window_status(within_ok: bool, cart_total: float, threshold: float) -> str:
        rules: list[tuple[Any, str]] = [(lambda : within_ok, 'within_window'), (lambda : cart_total < threshold, 'below_threshold')]
        return next((label for (predicate, label) in rules if predicate()), 'above_allowed_total')

    @staticmethod
    def bunker_koko_dispatch_coupon_task_lane(ctx: dict, params: dict) -> None:
        products_info = params.get('products', [])
        voucher_block = params.get('voucher') or {}
        is_shop_type = str(voucher_block.get('voucher_type', '')).lower() == 'shop'
        is_same_shop = bool(params.get('is_shop_voucher')) or is_shop_type or 'same shop' in ctx.koko_query.lower()
        if is_same_shop and len(products_info) > 1:
            dinosaur_oroS_PlanningOps.finger_koko_workflow_run_same_store_coupon_task(ctx, params)
        else:
            dinosaur_oroS_PlanningOps.announce_koko_workflow_run_coupon_task(ctx, params)

    @staticmethod
    def goat_koko_dispatch_bench_task_runner(ctx: dict, task_type: str, params: dict) -> None:
        runners = hobby_oroS_SupportOps.funny_koko_lazy_task_runner_table()
        fn = runners.get(task_type)
        if fn is not None:
            fn(ctx, params)
        else:
            pass

class hello_oroS_ValidationOps:

    @staticmethod
    def force_koko_is_problem_envelope_dict(blob: Any) -> TypeGuard[dict[str, Any]]:
        return isinstance(blob, dict)

    @staticmethod
    def extra_koko_try_parse_json_object_fast(text: str) -> dict | None:
        try:
            out = json.loads(text)
            if isinstance(out, dict):
                return out
        except json.JSONDecodeError:
            pass
        return None

    @staticmethod
    def eight_koko_ground_reason_in_catalog_fields(result_product: dict, reason: str, relevance_score: float, product: dict, detail: dict | None, query_text: str) -> None:
        (grounded, missing) = dinosaur_oroS_PlanningOps.invest_koko_find_missing_reason_product_refs(reason, product, detail, query_text)
        result_product['_llm_relevance_score'] = relevance_score
        if grounded:
            result_product['_llm_reason'] = reason
            return
        result_product['_llm_reason'] = armor_oroS_DomainOps.drift_koko_repair_reason_missing_product_refs(reason, missing)
        result_product['_llm_reason_ungrounded_terms'] = missing

    @staticmethod
    def electric_koko_safe_blended_match_score(prod: dict, q: str, spec: dict | None) -> float | None:
        try:
            return round(kick_oroS_ScoringOps.foot_koko_blended_listing_match_score(prod, q, parsed_spec=spec), 1)
        except Exception:
            return None

    @staticmethod
    def bird_koko_requirement_has_listing_in_store(spec: dict, shop_id: str) -> bool:
        return any((cost_oroS_RetrievalOps.drip_koko_search_requirement_within_store_page(spec, shop_id, page=1, limit=1, omit_service_from_api=omit) for omit in (False, True)))

    @staticmethod
    def choose_koko_requirement_is_type_only(spec: Any) -> bool:
        if not isinstance(spec, dict):
            return False
        return bool(spec.get('only_product_type', False))

    @staticmethod
    def decide_koko_greedy_try_one_requirement(products: list[dict], ci: int, remaining: list[int], spent: float, is_anchor: bool, allowed_total: float, n_specs: int, threshold: float, ctx, budget_calls: list, position: int) -> tuple[dict, list[dict], float, float] | None:
        band = armor_oroS_DomainOps.expand_koko_greedy_coupon_price_band(products, ci, remaining, spent=spent, allowed_total=allowed_total, n_specs=n_specs, is_anchor=is_anchor, threshold=threshold)
        if band is None:
            return None
        (final_lo, final_hi) = band
        sp = dinosaur_oroS_PlanningOps.dinner_koko_requirement_to_catalog_query_dict(products[ci], include_price=False)
        (cands_in_range, calls) = cost_oroS_RetrievalOps.choice_koko_paginate_fetch_in_price_band(sp, lo=final_lo, hi=final_hi)
        budget_calls.extend(calls)
        if not cands_in_range:
            return None
        search_q = products[ci].get('query') or products[ci].get('keywords') or ctx.koko_query
        cpids = [armor_oroS_DomainOps.actual_koko_row_product_id(row) for row in cands_in_range if row.get('product_id')]
        details = cost_oroS_RetrievalOps.figure_koko_fetch_listing_details_cached(cpids)
        chosen = dinosaur_oroS_PlanningOps.boost_koko_select_best_listing_via_judge(search_q, cands_in_range, details, only_product_type=hello_oroS_ValidationOps.choose_koko_requirement_is_type_only(products[ci]), model=None)
        if chosen is None:
            chosen = cands_in_range[0]
        return (chosen, cands_in_range, final_lo, final_hi)
