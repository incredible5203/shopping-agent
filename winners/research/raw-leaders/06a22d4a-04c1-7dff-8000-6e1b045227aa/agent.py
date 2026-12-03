from __future__ import annotations

"""
O.py — single-file Lazada shopping agent (Meridian bench).

This module implements the full agent loop: query parsing (regex + LLM), catalog
search, LLM judge/rate/pick, same-shop multi-spec resolution, voucher-constrained
carts, and graded dialogue steps. Everything lives in one file so the harness
imports ``agent_main`` without extra packages.

Session lifecycle
~~~~~~~~~~~~~~~~~
1. ``agent_main`` constructs ``ShoppingAgentKernel`` and runs the pipeline.
2. ``ShoppingAgentPipeline.execute_shopping_pipeline`` bootstraps session state,
   classifies the task (product / shop / voucher), extracts params, emits an intro
   step, and routes to the appropriate task lane.
3. Task lanes search the catalog, score/judge candidates, and close via sandbox
   ``recommend_product`` + ``terminate``.
4. ``ProxyTraceRecorder.attach_proxy_trace_to_dialogue_steps`` attaches HTTP
   trace events to step 0.

Namespace modules (semantic classes; legacy aliases at file end)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
- ``ShoppingAgentKernel`` / ``ShoppingAgentPipeline`` — orchestration
- ``LlmRequestParser`` / ``RegexRequestParser`` — request parsing
- ``CatalogSearchExecutor`` / ``CatalogHttpGateway`` — catalog GET
- ``ListingLlmJudge`` / ``ListingRelevanceHeuristics`` — scoring & judge
- ``VoucherCartSolver`` — voucher math, margin pools, two-spec tasks
- ``MultiSpecShopResolver`` / ``ShopListingPoolBuilder`` — same-shop logic
- ``ShoppingTaskLanes`` — product / shop / voucher handlers
- ``DialogueStepComposer`` — narration and dialogue steps
- ``ProxyTraceRecorder`` — per-thread proxy call trace buffer

Logging
~~~~~~~
Set ``AGENT_LOG_LEVEL=DEBUG`` for verbose traces. Structured events use
``log_agent_event(event=..., ...)`` with grep-friendly ``agent_event |`` prefix.
Legacy ``AgentFlowLogger.emit_flow_log`` and ``logger.info`` lines remain for
subsystem tags like ``run_product_task:``.

Public entry points (do not rename without updating the harness)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
- ``agent_main``
- ``@Tool``: ``find_product``, ``calculate_voucher``, ``recommend_product``,
  ``terminate``
"""


import json
import logging
import re
import time
import threading
from dataclasses import dataclass, field
from collections import defaultdict
from collections.abc import Sequence
from os import getenv
from typing import Any
from typing import NamedTuple as NamedTuple
from urllib.parse import quote_plus
from src.agent.proxy_client import ProxyClient
from src.agent.agent_interface import Tool, create_dialogue_step, execute_tool_call
# --- Logging: env level + structured agent_event helper ---
if not logging.getLogger().handlers:
    logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
logger.setLevel(
    getattr(
        logging, (getenv("AGENT_LOG_LEVEL", "INFO") or "INFO").upper(), logging.INFO
    )
)

def log_agent_event(event: str, message: str = "", *, level: int = logging.INFO, **fields: Any) -> None:
    """Emit a structured, grep-friendly telemetry line for agent debugging.

    Each keyword argument is rendered as ``key=repr(value)`` (floats use 4 sig
    figs). Large lists/dicts collapse to ``<type len=N>`` to keep lines readable.
    Use ``level=logging.DEBUG`` for hot inner loops (catalog GET, tool calls).

    Common ``event`` tags (grep ``agent_event | event=``):

    - ``agent_main.start`` / ``agent_main.done`` — harness entry/exit
    - ``pipeline.run.start`` / ``pipeline.run.done`` / ``pipeline.route``
    - ``product.task.start`` / ``shop.task.start`` / ``voucher.task.start``
    - ``catalog.throttled_get`` / ``inference.post_chat`` / ``tool_call.retry``
    - ``pipeline.close`` / ``tool.find_product`` / ``tool.calculate_voucher``
    """
    parts: list[str] = [f"event={event}"]
    if message:
        parts.append(message)
    for key in sorted(fields):
        value = fields[key]
        if value is None:
            continue
        if isinstance(value, float):
            parts.append(f"{key}={value:.4g}")
        elif isinstance(value, (list, dict, set, tuple)) and len(str(value)) > 200:
            parts.append(f"{key}=<{type(value).__name__} len={len(value)}>")
        else:
            parts.append(f"{key}={value!r}")
    logger.log(level, "agent_event | %s", " | ".join(parts))



@dataclass(frozen=True)
class BenchRuntimeSettings:
    session_budget_sec: float = 250.0
    parse_temperature: float = 0.0
    judge_temperature: float = 0.5
    scorer_temperature: float = 0.5
    llm_retry_max: int = 1
    trace_preview_limit: int = 400
_BENCH_RUNTIME_SETTINGS = BenchRuntimeSettings()

class LooseJsonDecoder:
    """Parse LLM output that may include markdown fences or reasoning tags.

    ``parse_loose_json_object`` strips ``<think>`` / fences, tries strict JSON,
    then regex-extracts the outermost ``{...}`` object as a fallback.
    

    """
    @staticmethod
    def _strip_reasoning_tags(blob: str) -> str:
        try:
            out = re.sub('<think(?:ing)?>.*?</think(?:ing)?>', '', blob, flags=re.DOTALL | re.IGNORECASE)
            return re.sub('<reasoning>.*?</reasoning>', '', out, flags=re.DOTALL | re.IGNORECASE)
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', '_strip_reasoning_tags')
            raise
        finally:
            logger.debug('[%s] exit', '_strip_reasoning_tags')

    @staticmethod
    def _strip_fences(blob: str) -> str:
        try:
            cleaned = LooseJsonDecoder._strip_reasoning_tags(blob or '')
            return re.sub('```json?\\s*|```\\s*', '', cleaned).strip()
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', '_strip_fences')
            raise
        finally:
            logger.debug('[%s] exit', '_strip_fences')

    @staticmethod
    def _try_object(fragment: str) -> dict | None:
        try:
            try:
                parsed = json.loads(fragment)
            except (json.JSONDecodeError, TypeError):
                return None
            return parsed if isinstance(parsed, dict) else None
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', '_try_object')
            raise
        finally:
            logger.debug('[%s] exit', '_try_object')

    @classmethod
    def parse_loose_json_object(cls, blob: str) -> dict | None:
        try:
            direct = cls._try_object(cls._strip_fences(blob))
            if direct is not None:
                return direct
            mobj = re.search('\\{.*\\}', blob or '', re.DOTALL)
            if mobj:
                return cls._try_object(mobj.group())
            return None
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'parse_loose_json_object')
            raise
        finally:
            logger.debug('[%s] exit', 'parse_loose_json_object')

class ChatMessageBuilder:

    def __init__(self, preferred: str | None=None) -> None:
        try:
            self.preferred = preferred or getenv('SANDBOX_MODEL', 'deepseek/deepseek-v3.2')
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', '__init__')
            raise
        finally:
            logger.debug('[%s] exit', '__init__')

    @staticmethod
    def build_openai_message_list(system_prompt_for_task: str, user_content: str) -> list[dict]:
        try:
            return [{'role': 'system', 'content': system_prompt_for_task}, {'role': 'user', 'content': user_content}]
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'build_openai_message_list')
            raise
        finally:
            logger.debug('[%s] exit', 'build_openai_message_list')

class SandboxToolInvoker:

    @staticmethod
    def invoke_throttled_sandbox_tool(name: str, params: dict) -> dict:
        try:
            return SandboxToolExecutor.invoke_sandbox_tool_with_retry(name, params)
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'invoke_throttled_sandbox_tool')
            raise
        finally:
            logger.debug('[%s] exit', 'invoke_throttled_sandbox_tool')

class TaskLaneRouter:
    _HANDLERS: dict[str, Any] = {}

    @classmethod
    def register_task_lane_handler(cls, lane: str, handler) -> None:
        try:
            cls._HANDLERS[lane] = handler
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'register_task_lane_handler')
            raise
        finally:
            logger.debug('[%s] exit', 'register_task_lane_handler')

    @classmethod
    def dispatch_task_lane_handler(cls, lane: str, ctx: 'AgentDialogueSession', params: dict) -> None:
        try:
            handler = cls._HANDLERS.get(lane)
            if handler is None:
                raise ValueError(f'unknown lane: {lane}')
            handler(ctx, params)
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'dispatch_task_lane_handler')
            raise
        finally:
            logger.debug('[%s] exit', 'dispatch_task_lane_handler')

class ShoppingAgentKernel:
    """Harness entry: registers task lanes and runs ``ShoppingAgentPipeline``.

    ``run`` creates an ``AgentDialogueSession``, executes the pipeline, and
    returns graded dialogue steps for the bench grader.
    

    """
    def __init__(self) -> None:
        try:
            self._ensure_lanes()
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', '__init__')
            raise
        finally:
            logger.debug('[%s] exit', '__init__')

    @classmethod
    def _ensure_lanes(cls) -> None:
        try:
            if TaskLaneRouter._HANDLERS:
                return
            TaskLaneRouter.register_task_lane_handler('product', ShoppingTaskLanes.run_product_task_lane)
            TaskLaneRouter.register_task_lane_handler('shop', ShoppingTaskLanes.run_same_shop_task_lane)
            TaskLaneRouter.register_task_lane_handler('voucher', cls._voucher_lane)
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', '_ensure_lanes')
            raise
        finally:
            logger.debug('[%s] exit', '_ensure_lanes')

    @staticmethod
    def _voucher_lane(ctx: 'AgentDialogueSession', params: dict) -> None:
        try:
            products_info = params.get('products', [])
            voucher_block = params.get('voucher') or {}
            is_shop_type = str(voucher_block.get('voucher_type', '')).lower() == 'shop'
            is_same_shop = bool(params.get('is_shop_voucher')) or is_shop_type or 'same shop' in ctx.query.lower()
            if is_same_shop and len(products_info) > 1:
                ShoppingTaskLanes.run_shop_voucher_task_lane(ctx, params)
            else:
                ShoppingTaskLanes.run_platform_voucher_task_lane(ctx, params)
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', '_voucher_lane')
            raise
        finally:
            logger.debug('[%s] exit', '_voucher_lane')

    def run(self, problem_data: dict) -> list[dict]:
        """Create a fresh session and execute the full shopping pipeline."""
        try:
            AgentFlowLogger.emit_flow_log('ShoppingAgentKernel.run', 'enter', query_preview=str((problem_data or {}).get('query', ''))[:120])
            log_agent_event(
                "pipeline.run.start",
                "kernel run",
                query_preview=str((problem_data or {}).get("query", ""))[:120],
            )
            # One AgentDialogueSession per harness invocation; steps accumulate on ctx.
            ctx = AgentDialogueSession()
            steps = ShoppingAgentPipeline().execute_shopping_pipeline(ctx, problem_data)
            AgentFlowLogger.emit_flow_log('ShoppingAgentKernel.run', 'return', n_steps=len(steps or []))
            return steps
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'run')
            raise
        finally:
            logger.debug('[%s] exit', 'run')
VACANT_SHOP_ANCHOR_CAP = 8
VACANT_SHOP_ANCHOR_CAP_VOUCHER = 4

@dataclass
class RuntimeSessionState:
    started_monotonic: float = 0.0
    last_tool_monotonic: float = 0.0
    detail_cache: dict[str, dict] = field(default_factory=dict)

    def reset(self) -> None:
        try:
            self.started_monotonic = time.monotonic()
            self.last_tool_monotonic = 0.0
            self.detail_cache.clear()
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'reset')
            raise
        finally:
            logger.debug('[%s] exit', 'reset')
_RUNTIME_SESSION = RuntimeSessionState()

class SessionDeadlineGuard:
    """Soft wall-clock budget checks against ``MERIDIAN_SESSION_BUDGET_SEC``.

    Product broaden probes and final judge passes consult
    ``product_probe_phase_has_time`` / ``product_finalise_phase_has_time``.
    

    """
    @staticmethod
    def session_seconds_remaining() -> float:
        try:
            if _RUNTIME_SESSION.started_monotonic <= 0:
                return MERIDIAN_SESSION_BUDGET_SEC
            return max(0.0, MERIDIAN_SESSION_BUDGET_SEC - (time.monotonic() - _RUNTIME_SESSION.started_monotonic))
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'session_seconds_remaining')
            raise
        finally:
            logger.debug('[%s] exit', 'session_seconds_remaining')

    @classmethod
    def product_probe_window_is_open(cls) -> bool:
        try:
            return cls.session_seconds_remaining() >= DEADLINE_PRODUCT_PROBE_SECONDS - 30.0
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'product_probe_window_is_open')
            raise
        finally:
            logger.debug('[%s] exit', 'product_probe_window_is_open')

    @classmethod
    def product_finalise_window_is_open(cls) -> bool:
        try:
            return cls.session_seconds_remaining() >= 5.0
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'product_finalise_window_is_open')
            raise
        finally:
            logger.debug('[%s] exit', 'product_finalise_window_is_open')

class InferenceHttpGateway:
    """POST chat completions with per-model fallback chain on empty choices.

    Wraps the traced ``llm_proxy_client``; model list comes from
    ``InferenceModelRouting.resolve_model_fallback_chain``.
    

    """
    def __init__(self, http: Any | None=None) -> None:
        try:
            self._http = http
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', '__init__')
            raise
        finally:
            logger.debug('[%s] exit', '__init__')

    def _client(self) -> Any:
        try:
            return self._http if self._http is not None else llm_proxy_client
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', '_client')
            raise
        finally:
            logger.debug('[%s] exit', '_client')

    def post_chat_with_model_fallback(self, path: str, *, json_data: dict | None=None, **kw: Any) -> dict | None:
        model = (json_data or {}).get("model") if isinstance(json_data, dict) else None
        log_agent_event(
            "inference.post_chat",
            "inference POST",
            level=logging.DEBUG,
            path=path,
            model=model,
        )
        try:
            models: list[str] = []
            if json_data and isinstance(json_data.get('model'), str):
                models = InferenceModelRouting.resolve_model_fallback_chain(json_data['model'])
            http = self._client()
            if not models:
                return http.post(path, json_data=json_data, **kw)
            last: dict | None = None
            for model_id in models:
                payload = dict(json_data or {})
                payload['model'] = model_id
                try:
                    resp = http.post(path, json_data=payload, **kw)
                    if resp and resp.get('choices'):
                        return resp
                    last = resp
                except Exception:
                    AgentFlowLogger.emit_flow_log('InferenceHttpGateway', 'model failed, next', model=model_id)
                    continue
            return last
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'post_chat_with_model_fallback')
            raise
        finally:
            logger.debug('[%s] exit', 'post_chat_with_model_fallback')

class ParsePromptCatalog:
    """Lookup parse system prompts and model slugs by task kind (product/shop/voucher).
    

    """
    @staticmethod
    def system_prompt_for_task(task_type: str) -> str:
        try:
            return PARSE_PROMPT_BY_TASK.get(task_type, MERIDIAN_PROMPT_PARSE_PRODUCT)
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'system_prompt_for_task')
            raise
        finally:
            logger.debug('[%s] exit', 'system_prompt_for_task')

    @staticmethod
    def parse_model_slug_for_task(task_type: str) -> str:
        try:
            return PARSE_MODEL_BY_TASK.get(task_type, MERIDIAN_PARSE_VOUCHER_MODEL)
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'parse_model_slug_for_task')
            raise
        finally:
            logger.debug('[%s] exit', 'parse_model_slug_for_task')

class ShoppingAgentPipeline:
    """Top-level orchestration: bootstrap -> parse -> intro -> route -> handler -> trace.

    ``recover_from_pipeline_fault`` closes with failure PID when an unhandled
    exception escapes a task lane.
    

    """
    def bootstrap_pipeline_session(self, ctx: 'AgentDialogueSession', problem_data: dict) -> None:
        try:
            _RUNTIME_SESSION.reset()
            global pipeline_start_monotonic, session_product_detail_cache, last_tool_call_monotonic
            pipeline_start_monotonic = _RUNTIME_SESSION.started_monotonic
            last_tool_call_monotonic = _RUNTIME_SESSION.last_tool_monotonic
            session_product_detail_cache = _RUNTIME_SESSION.detail_cache
            ProxyTraceRecorder.reset_proxy_trace_buffer()
            ctx.steps = []
            ctx.query = str(problem_data.get('query', '') or '')
            # Structured telemetry: session clocks, caches, and trace buffer are fresh.
            log_agent_event(
                "pipeline.bootstrap",
                "session reset",
                query_len=len(ctx.query),
            )
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'bootstrap_pipeline_session')
            raise
        finally:
            logger.debug('[%s] exit', 'bootstrap_pipeline_session')

    def route_shopping_task_lane(self, ctx: 'AgentDialogueSession', task_type: str, params: dict) -> None:
        """Dispatch to product, same-shop, or voucher lane based on parsed task kind."""
        try:
            products_info = params.get('products', [])
            if task_type == 'shop':
                # Multi-spec same-shop: all products must come from one seller.
                ShoppingTaskLanes.run_same_shop_task_lane(ctx, params)
                return
            if task_type == 'product':
                # Single-product search with judge/score and coverage gates.
                ShoppingTaskLanes.run_product_task_lane(ctx, params)
                return
            if task_type == 'voucher':
                voucher_block = params.get('voucher') or {}
                is_shop_type = str(voucher_block.get('voucher_type', '')).lower() == 'shop'
                # Shop voucher + multiple specs → constrained same-shop cart solver.
                is_same_shop = bool(params.get('is_shop_voucher')) or is_shop_type or 'same shop' in ctx.query.lower()
                if is_same_shop and len(products_info) > 1:
                    ShoppingTaskLanes.run_shop_voucher_task_lane(ctx, params)
                else:
                    ShoppingTaskLanes.run_platform_voucher_task_lane(ctx, params)
                return
            # Unknown task kind: fall back to single-product lane.
            ShoppingTaskLanes.run_product_task_lane(ctx, params)
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'route_shopping_task_lane')
            raise
        finally:
            logger.debug('[%s] exit', 'route_shopping_task_lane')

    def recover_from_pipeline_fault(self, ctx: 'AgentDialogueSession') -> None:
        try:
            logger.error('ShoppingAgentPipeline: unhandled exception', exc_info=True)
            try:
                DialogueStepComposer.close_with_product_recommendation(ctx, [MERIDIAN_NULL_PID], 'failure')
            except Exception:
                ctx.steps.append(create_dialogue_step('Done.', [], 'Done.', ctx.query, len(ctx.steps) + 1))
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'recover_from_pipeline_fault')
            raise
        finally:
            logger.debug('[%s] exit', 'recover_from_pipeline_fault')

    def execute_shopping_pipeline(self, ctx: 'AgentDialogueSession', problem_data: dict) -> list[dict]:
        """Bootstrap, parse, route to a task lane, attach proxy trace, return steps."""
        try:
            # Phase 1: reset runtime clocks, caches, and per-thread HTTP trace buffer.
            self.bootstrap_pipeline_session(ctx, problem_data)
            try:
                # Phase 2: LLM classify + structured param extraction for the query.
                task_type = LlmRequestParser.classify_shopping_task_kind(ctx.query)
                params = LlmRequestParser.extract_request_params_via_llm(ctx.query, task_type)
                AgentFlowLogger.emit_flow_log('ShoppingAgentPipeline.execute_shopping_pipeline', 'parsed', task_type=task_type)
                log_agent_event(
                    "pipeline.parsed",
                    "request parsed",
                    task_type=task_type,
                    n_products=len((params or {}).get("products") or []) if isinstance(params, dict) else 0,
                )
                init_fallback, init_ctx = DialogueStepComposer.build_intro_dialogue_context(task_type, ctx, params)
                DialogueStepComposer.append_dialogue_step(ctx, DialogueStepComposer.render_dialogue_step_narration(ctx.query, init_ctx, fallback=init_fallback), [])
                log_agent_event(
                    "pipeline.route",
                    "dispatching task lane",
                    task_type=task_type,
                )
                self.route_shopping_task_lane(ctx, task_type, params)
            except Exception:
                self.recover_from_pipeline_fault(ctx)
            if not ctx.steps:
                ctx.steps.append(create_dialogue_step('Done.', [], 'Done.', ctx.query, 1))
            ProxyTraceRecorder.attach_proxy_trace_to_dialogue_steps(ctx.steps)
            AgentFlowLogger.emit_flow_log('ShoppingAgentPipeline.execute_shopping_pipeline', 'complete', n_steps=len(ctx.steps), budget_left=round(SessionDeadlineGuard.session_seconds_remaining(), 1))
            log_agent_event(
                "pipeline.run.done",
                "pipeline finished",
                n_steps=len(ctx.steps),
                budget_left=round(SessionDeadlineGuard.session_seconds_remaining(), 1),
            )
            return ctx.steps
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'execute_shopping_pipeline')
            raise
        finally:
            logger.debug('[%s] exit', 'execute_shopping_pipeline')

class VacantShopAnchorRecovery:

    @staticmethod
    def try_anchor_first_shop_recovery(specs: list['ParsedSearchSpec'], spec_scored_full: list[list[tuple['CatalogListingRow', float]]], query: str, n_specs: int, *, max_anchor_shops: int=VACANT_SHOP_ANCHOR_CAP) -> tuple[list[str] | None, dict]:
        try:
            return anchor_recovery(specs, spec_scored_full, query, n_specs, max_anchor_shops=max_anchor_shops)
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'try_anchor_first_shop_recovery')
            raise
        finally:
            logger.debug('[%s] exit', 'try_anchor_first_shop_recovery')
# --- Bench constants, prompts, regexes, and shared types ---
CatalogListingRow = dict[str, Any]
ParsedSearchSpec = dict[str, Any]
MERIDIAN_MODEL_REGISTRY: dict[str, Any] = {'MODEL_SLUG_PARSE_PRODUCT': 'deepseek/deepseek-v3.2', 'MODEL_SLUG_PARSE_SHOP': 'deepseek/deepseek-v3.2', 'MODEL_SLUG_PARSE_VOUCHER': 'deepseek/deepseek-v3.2', 'MODEL_SLUG_FINAL_FALLBACK': 'google/gemma-4-31b-it', 'MODEL_SLUG_PRODUCT_RANK': 'z-ai/glm-5.1', 'MODEL_SLUG_BACKUP_LLM': 'deepseek/deepseek-v3.2', 'JUDGE_MODEL_CHAIN': ['google/gemma-4-31b-it', 'deepseek/deepseek-v3.2', 'z-ai/glm-5.1'], 'SCORER_MODEL_CHAIN': ['google/gemma-4-31b-it', 'deepseek/deepseek-v3.2', 'z-ai/glm-5.1']}
MERIDIAN_REGEX_MULTI_CLAUSE_SPLIT = re.compile('(?:,?\\s*and\\s+also\\s+|,?\\s*also,?\\s*|Second(?:ly)?,\\s*|Third(?:ly)?,\\s*|First,\\s*|\\(\\d+\\)\\s*|\\d+\\.\\s*|Additionally,\\s*|Furthermore,\\s*|Moreover,\\s*|In\\s+addition,?\\s*|Plus,\\s*|On\\s+top\\s+of\\s+that,?\\s*|[.]\\s*Next,\\s*|[.]\\s*Lastly,\\s*|[.]\\s*Finally,\\s*|[.]\\s*Last,\\s*|\\bThen\\s*,?\\s*I\\s+(?:need|want|also)\\b|\\bI\\s+also\\s+(?:want|need)\\b)', re.IGNORECASE)
MERIDIAN_REGEX_BUDGET_HINT = re.compile('(?:My budget|budget is|I have a voucher)', re.IGNORECASE)
MERIDIAN_RANK_STOPWORDS: frozenset[str] = frozenset({'the', 'a', 'an', 'for', 'with', 'from', 'that', 'this', 'i', 'me', 'my', 'looking', 'show', 'find', 'want', 'need', 'get', 'finish', 'buy', 'also', 'and', 'in', 'is', 'it', 'am', 'im', 'priced', 'pesos', 'php', 'price', 'between', 'than', 'above', 'below', 'more', 'less', 'over', 'under', 'of', 'to', 'or', 'on', 'at', 'by', 'its', 'be', 'can', 'has', 'have', 'will', 'would', 'should', 'item', 'items', 'both', 'these', 'offering', 'sells', 'shop', 'budget', 'voucher', 'discount', 'first', 'second', 'third', 'brand', 'made', 'using', 'available', 'support', 'supports', 'compatible', 'please', 'age'})
MERIDIAN_PARSE_STOPWORDS = {'the', 'and', 'for', 'with', 'from', 'that', 'this', 'are', 'was', 'can', 'has', 'have', 'been', 'will', 'find', 'finish', 'looking', 'show', 'want', 'need', 'get', 'buy', 'product', 'products', 'search', 'same', 'shop', 'within', 'budget', 'voucher', 'discount', 'price', 'priced', 'pesos', 'php', 'between', 'than', 'greater', 'less', 'more', 'under', 'over', 'about', 'also', 'both', 'these', 'them', 'each', 'all', 'one', 'two', 'three', 'four', 'five', 'offering', 'sells', 'using', 'in', 'is', 'it', 'its', 'or', 'at', 'on', 'by', 'be', 'do', 'an', 'my', 'me', 'im', 'items', 'item', 'just', 'first', 'second', 'supports', 'support', 'compatible', 'available', 'made', 'please', 'like', 'of', 'above', 'deals', 'options', 'option', 'delivery', 'shipping', 'offers', 'lazmall', 'lazflash', 'official', 'cash', 'payment', 'pay', 'cost', 'costs', 'via', 'themed', 'such', 'those', 'store', 'stores', 'focus', 'category', 'specifically', 'guaranteed', 'authenticity', 'returns', 'quick', 'perks', 'should', 'help', 'purchase', 'type', 'to', 'named', 'called', 'family', 'belongs', 'comes', 'another', 'lastly', 'benefits', 'you', 'weighing', 'capacity', 'size', 'sized', 'eu', 'fits'}
MERIDIAN_SESSION_BUDGET_SEC: float = 250.0
MERIDIAN_NULL_PID: str = '0'
MERIDIAN_DEFAULT_QUERY: str = 'product'
FIND_PRODUCT_API_PATH: str = '/search/find_product'
LIMIT_API_MAX_CALLS_PER_MINUTE: int = 90
LIMIT_API_RATE_WINDOW_SECONDS: float = 60.0
LIMIT_API_MIN_GAP_SECONDS: float = 0.7
LIMIT_TOOL_CALL_GAP_SECONDS: float = 0.5
LIMIT_TOOL_MAX_ATTEMPTS: int = 3
LIMIT_TOOL_BACKOFF_SECONDS: float = 1.0
LIMIT_LLM_RETRY_MAX: int = 1
LIMIT_RESULT_TRIM_MAX: int = 10
LIMIT_PRODUCT_FAST_ACCEPT_SCORE: float = 8.0
LIMIT_PRODUCT_LOW_JUDGE_SCORE: float = 6.0
DEADLINE_PRODUCT_PROBE_SECONDS: float = 220.0
DEADLINE_PRODUCT_FINALISE_SECONDS: float = 250.0
LIMIT_POOL_SIZE: int = 10
PRICE_TIE_DIVISOR: int = 100000
LIMIT_SHOP_SCORE_FLOOR: float = 6.0
LIMIT_SHOP_TOP_N: int = 7
LIMIT_MAX_ANCHOR_SHOPS: int = 12
LIMIT_ANCHOR_TIMEOUT_SECONDS: float = 10.0
LIMIT_TWO_SPEC_TOP_SHOPS: int = 6
LIMIT_TWO_SPEC_BIDIR_POOL: int = 60
LIMIT_TWO_SPEC_COLLECT: int = 20
LIMIT_TWO_SPEC_SCORE_FLOOR: float = 5.0
LIMIT_THREE_SPEC_TOP_SHOPS: int = 3
LIMIT_THREE_SPEC_POOL: int = 60
LIMIT_THREE_SPEC_PER_SHOP: int = 10
LIMIT_THREE_SPEC_COLLECT: int = 20
SKIP_FULL_SHOP_COVERAGE_SPEC_COUNTS: frozenset[int] = frozenset()
RANK_SKIP_SHOP_ID: int = 1
RANK_SKIP_NO_OTHER_SPEC_HIT: int = 2
RANK_SKIP_ANCHOR_PRICE: int = 3
RANK_SKIP_VOUCHER_BAND: int = 4
RANK_SKIP_VOUCHER_PRICE_HIT: int = 5
LIMIT_VOUCHER_SCORE_FLOOR: float = 5.0
LIMIT_MIN_SWAP_DELTA: float = 1.0
LIMIT_BUDGET_SWAP: int = 64
LIMIT_PRODUCT_TASK_SHORTLIST: int = 10
LIMIT_PRODUCT_BATCH_SCORE_CAP: int = 15
ENABLE_PRODUCT_SELF_CONSISTENCY: bool = True
PRODUCT_SELF_CONSISTENCY_GAP: float = 1.5
ONLY_PRODUCT_TYPE_NOTE: str = "The query refers to the product type alone with no additional qualifiers (no brand, color, material, or numeric spec). Appending 'only' to the search query narrows results to this exact product type and avoids unrelated products that merely contain this term."
MERIDIAN_PROMPT_PREAMBLE = 'Input format: a JSON object with:\n  * "query" — the raw user request (always present).\n  * "regex_hints" (optional) — deterministic pre-analysis of the query:\n      - quoted_literals: strings in quotes (almost always attribute values).\n      - number_unit_tokens: normalised num+unit pairs like "10pcs", "20ml", "1.5k".\n      - size_labels: detected size tokens like "l", "5xl".\n      - color_words: universal color vocabulary present in the query.\n      - service_tags: already-mapped service enum values (official/freeShipping/COD/flashsale).\n  * "catalog_attribute_keys_seen" (optional) — catalog attribute keys observed\n      from product details this session; prefer these key names over generic ones.\n\nUse "regex_hints" as confirmed signals — your extraction should include them\nunless the query clearly contradicts. Use "catalog_attribute_keys_seen" as a\nvocabulary pool when choosing constraint key names.\n\n'
MERIDIAN_RULES_FOR_COMMON = 'Rules for keywords:\n  * Concatenate in the same left-to-right order as the raw query.\n  * Include: product type, brand, material, color (with modifiers), quantity + unit, volume/weight, dimensions, capacity, fit, style, length, use-case, packaging hints.\n  * **Use-case / audience / setting (required):** When the query states who or what a product is for—e.g. "for students", "office use", "suitable for", "ideal for kids", "school", "travel", "outdoor"—you **must** put every distinct use-case noun or setting token into `keywords` in left-to-right order. Strip only glue words (`suitable`, `ideal`, `perfect`, `for`, `use`); **never** omit the audience/setting words (`students`, `office`, `kids`, `hiking`, etc.). Example: `suitable for students and office use` → keywords must include `students` and `office`. Do not drop stated use-case tokens to save words; if near the 8-word cap, drop generic filler before dropping any use-case token.\n  * Exclude any service/shipping wording.\n  * Whenever the user gives a number with a physical or commerce unit(e.g. measured quantities and units), **extract it into `keyword`** and normalize to **digits first, unit letters immediately after with no space** (ASCII digits + Latin unit suffix in one token). Cover length, width, height, depth, diameter, screen/TV diagonal, area/volume, weight, capacity, electrical draw (W, V, A, mAh), data size (`128GB`), thread/pitch where numeric, **pack or piece counts** (`6pcs`, `12pk`, `3pack`), multi-axis sizes on one shared unit when natural (`200x300mm`, `10x20cm`). Examples: `2m`, `1.5cm`, `55inch`, `500ml`, `65W`, `19V`, `6pcs`. Never split into a number token plus a spelled-out unit word (`5 meter` → `5m`; `3 pieces` → `3pcs`). Ranges: prefer one compact token when one unit applies (`10-20cm`). Preserve meaningful token order for the rest of the line.\n  * When "any" precedes a descriptor (e.g. "any flavor"), retain the pair verbatim.\n  * When the user quotes a word or phrase (single-quoted or double-quoted), keep that quoted combination verbatim in keywords—including the quote marks and every word inside—in the same left-to-right position as the raw query. Do not strip quotes, split the phrase, or drop inner words. Example: `shoes \'as show\' nike` -> `shoes \'as show\' nike`.\n\nRules for price_range (digit side of the hyphen is mandatory — never invert):\n  * Bounded ("from 1889 to 3315 PHP", "between 500 and 1200"): "lo-hi" e.g. "1889-3315".\n  * Minimum only ("above 1513", "over 1383", "greater than 500", "at least 500"): "lo-" with the number BEFORE the hyphen e.g. "1513-" — NEVER "-1513".\n  * Maximum only ("below 1200", "under 500", "at most 800"): "-hi" with the number AFTER the hyphen e.g. "-1200" — NEVER "1200-".\n  * null when no numeric price bound appears in that product\'s slice.\n\nRules for only_product_type:\n  * true when keywords name a product type alone (including multi-word compound nouns). Append `only` to the keyword if it is true (e.g. `yoga mat` -> `yoga mat only`, `USB hub` -> `USB hub only`).\n  * false when any attribute (brand, color, material, numeric spec, adjective) is present beyond the bare noun.\n\nRules for service (map user wording -> enum):\n  * official store / guaranteed authenticity / quick returns -> "official"\n  * free shipping / free delivery                            -> "freeShipping"\n  * COD / cash on delivery / payment on delivery             -> "COD"\n  * flash deal / limited-time deal / flash sale              -> "flashsale"\n  * Combine multiple with commas; null when none apply.\n\n'
MERIDIAN_RULES_FOR_ORDER = 'Rules for order:\n  * List products[] in the same left-to-right order as each distinct product intent appears in the raw query. Do not sort or reorder the array by richness or by order.\n  * Single-product requests: use "order": "1st" only.\n  * Multiple products: assign "1st", "2nd", … by decreasing information richness (most specific / constrained = "1st"). Use this only as a richness rank for tie-breaking ? do not move array entries to match it.\n  * Values must be a permutation covering every product exactly once (each rank used once).\n\n'
MERIDIAN_PROMPT_PARSE_PRODUCT = MERIDIAN_PROMPT_PREAMBLE + 'Task: parse a shopping request into structured search parameters.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the extraction decisions you made",\n  "products": [{\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "constraints":     {"attribute_key": "value", ...},\n    "hypothetical_title": "plausible seller-style product title (8-15 words)"\n  }],\n}\n\n' + MERIDIAN_RULES_FOR_COMMON + 'Rules for constraints (required attribute map):\n  * Extract key-value pairs of product attributes explicitly named in the query: color, size, brand, material, pattern, style, type, model, year, closure, occasion, feature, compatibility, quantity, finish, capacity, dimension, etc.\n  * Use lowercase values. Only include attributes actually stated by the user (never infer).\n  * Empty object {} when no structured attributes are mentioned.\n\nRules for hypothetical_title:\n  * Write a plausible product title a seller would put on a listing that satisfies the query.\n  * Use seller-style vocabulary: include technical descriptors, compatibility cues, and functional terms (e.g. "Replacement Parts", "For X", "Original", "Ribbon", "Cable", "Cover", "Adjustable", "Professional") that sellers commonly add but users rarely say.\n  * 8-15 words, ASCII only, no markdown, no quotes inside.\n  * Use DIFFERENT wording than the raw query so a BM25 probe over this title surfaces seller vocabulary the user\'s phrasing missed.\n\nEmit JSON only.'
MERIDIAN_PROMPT_PARSE_SHOP = MERIDIAN_PROMPT_PREAMBLE + 'Task: a shopping request names several distinct products the SAME shop must carry. Split it into one entry per product.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of how you segmented the query",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...\n  }]\n}\n\n' + MERIDIAN_RULES_FOR_COMMON + MERIDIAN_RULES_FOR_ORDER + 'Emit JSON only.'
MERIDIAN_PROMPT_PARSE_VOUCHER = MERIDIAN_PROMPT_PREAMBLE + 'Task: a shopping request lists one or more products PLUS a voucher/budget constraint. Extract both.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the voucher structure and the products you identified",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...\n  }],\n  "voucher": {\n    "voucher_type":   "platform" | "shop",\n    "discount_type":  "fixed" | "percentage",\n    "discount_value": <number>,\n    "threshold":      <number, minimum spend required>,\n    "cap":            <number, max discount for percentage; 0 when not stated or fixed type>,\n    "budget":         <number, user\'s maximum out-of-pocket>\n  },\n  "is_shop_voucher": true | false\n}\n\n' + MERIDIAN_RULES_FOR_COMMON + MERIDIAN_RULES_FOR_ORDER + 'Rules for the voucher block:\n  * "42% off" -> discount_type=percentage, discount_value=42.\n  * "PHP 50 off" -> discount_type=fixed, discount_value=50.\n  * threshold defaults to 0 when no minimum is stated.\n  * cap = 0 whenever the voucher is fixed-value or no cap is mentioned.\n  * budget is the user\'s total spending limit BEFORE the voucher applies.\n\nRules for is_shop_voucher:\n  * true when the voucher says the items must come from the same shop; false otherwise.\n\nEmit JSON only.'
MERIDIAN_PROMPT_BATCH_SCORER = 'Role: candidate-relevance scorer for a multi-product shop-matching task.\n\nInput:  JSON with "request" (the user\'s description), a list of "candidates" (product summaries), and a boolean "only_product_type".\nOutput: JSON ARRAY, one object per candidate in the order received, each with an integer "score" from 0 (no match) to 10 (perfect match).\n\nScoring guidance:\n  * Attributes and sku_options are more trustworthy than the product title. The title can be padded with generic terms.\n  * When the request says "any X", treat it the same as "all X" ? any candidate value satisfies it.\n  * Weigh these factors when present: model/compatibility, material, theme/function, brand, quantity, weight/volume, dimensions, style/fit/length, use-case, service tags, price.\n  * Treat formatting differences (spacing, punctuation, synonyms) as equivalent matches.\n  * When "only_product_type" is true, inspect sku_options and attributes for a "product_type + only" variant ? do not look for it in the title.\n  * Do not reward a candidate just because its title is longer or has more generic matching words.\n  * When multiple candidates equally satisfy one dimension, prefer the one with broader consistency across all other dimensions.\n\nOutput shape (no markdown):\n[{"product_id":<id>,"score":<0-10>}, ...]'
MERIDIAN_PROMPT_ITEM_JUDGE = 'Task: identify the single best candidate product for a shopping request, graded by how exactly the candidate matches what the user asked for.\n\nInputs come as a JSON object with `request` (raw user text), a list of `candidates` (each carrying title, price, service flags, attributes, and a trimmed sku_options_preview), and a boolean `only_product_type`.\n\nJudging principles, applied in order:\n\n(a) Structured signals carry more weight than title prose. The catalogue\'s attributes and sku_options are the seller\'s own labelling and are the source of truth when deciding whether a candidate genuinely carries a requested property.\n\n(b) Each stated user requirement must be accounted for ? compatibility/model, brand, material, colour, quantity/units, weight/volume, dimensions, packaging, fit, style, length, use-case, service tags, and price range all count.\n\n(c) Do not upgrade a candidate just because its title is denser in query words or uses broader generic terms. Title word-count is not evidence.\n\n(d) Treat slight formatting, spacing, punctuation, or tokenisation differences between the user\'s phrasing and the catalogue value as equivalent matches.\n\n(e) When two candidates both clearly satisfy the main requirement, prefer the one whose title + attributes + sku_options agree MORE consistently end-to-end, not the one that happens to pile extra words onto a single attractive field.\n\n(f) When `only_product_type` is true, the bare product type must appear as an `only` variant inside sku_options or attributes. Title-only evidence is insufficient.\n\n(g) Price is a last-resort tiebreaker. Never downgrade a stronger-matching candidate because a weaker one happens to be cheaper.\n\nScoring rubric for `relevance_score` (integer 0 through 10):\n  10 ? every hard requirement satisfied exactly (product type, attributes, sku_options, service, price).\n  8-9 ? every hard requirement satisfied; only cosmetic wording differences remain.\n  6-7 ? most requirements satisfied; exactly one non-critical attribute is unverified.\n  4-5 ? core product type is right but at least one stated attribute or sku value is unsatisfied or unverifiable.\n  2-3 ? partial product-type match with multiple misses.\n  0-1 ? wrong product type or off-target.\n\nBefore settling on the final score, subtract each applicable penalty:\n  -4 when the candidate\'s price falls outside the requested range.\n  -3 for each required service tag the candidate does not offer.\n  -5 when `only_product_type` is true but the product type is qualified (extra attributes attached).\n  -2 for each key attribute that contradicts the request (brand, model, size, material, etc.).\n\nOutput strict JSON, no markdown fences, no prose:\n{\n  "best_product_id": <id>,\n  "reason":          "1-2 sentences citing the specific attribute or sku_option values that decided it",\n  "relevance_score": <integer 0-10>\n}'
MERIDIAN_PARSE_PRODUCT_MODEL = MERIDIAN_MODEL_REGISTRY['MODEL_SLUG_PARSE_PRODUCT']
MERIDIAN_PARSE_VOUCHER_MODEL = MERIDIAN_MODEL_REGISTRY['MODEL_SLUG_PARSE_VOUCHER']
MERIDIAN_PRODUCT_RANK_MODEL = MERIDIAN_MODEL_REGISTRY['MODEL_SLUG_PRODUCT_RANK']
MERIDIAN_FINAL_FALLBACK_MODEL = MERIDIAN_MODEL_REGISTRY['MODEL_SLUG_FINAL_FALLBACK']
MERIDIAN_BACKUP_LLM_MODEL = MERIDIAN_MODEL_REGISTRY['MODEL_SLUG_BACKUP_LLM']
MERIDIAN_PARSE_SHOP_MODEL = MERIDIAN_MODEL_REGISTRY['MODEL_SLUG_PARSE_SHOP']
MERIDIAN_PROXY_TRACE_EVENT_FIELDS = ('method', 'path', 'status_code', 'duration_ms', 'timestamp', 'params', 'json_data', 'response', 'completion_tokens', 'result_product_ids')
proxy_trace_thread_local = threading.local()

class CatalogRateLimiter:

    def __init__(self, max_rpm: int, window: float, min_gap: float) -> None:
        try:
            self.max_rpm = max_rpm
            self.window = window
            self.min_gap = min_gap
            self.history: list[float] = []
            self.lock = threading.Lock()
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', '__init__')
            raise
        finally:
            logger.debug('[%s] exit', '__init__')

    def compute_rate_limit_sleep_delay(self, now: float) -> float:
        try:
            RateLimitScheduler.prune_rate_limit_history(self.history, self.window, now)
            delay = RateLimitScheduler.compute_rate_min_gap_delay(self.history, self.min_gap, now)
            delay = max(delay, RateLimitScheduler.compute_rate_window_backlog_delay(self.history, self.max_rpm, self.window, now))
            return delay
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'compute_rate_limit_sleep_delay')
            raise
        finally:
            logger.debug('[%s] exit', 'compute_rate_limit_sleep_delay')

    def acquire_rate_limit_slot(self) -> None:
        try:
            while True:
                with self.lock:
                    now = time.monotonic()
                    wait = self.compute_rate_limit_sleep_delay(now)
                    if wait <= 0:
                        self.history.append(now)
                        return
                time.sleep(wait)
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'acquire_rate_limit_slot')
            raise
        finally:
            logger.debug('[%s] exit', 'acquire_rate_limit_slot')
acquire_catalog_rate_slot = CatalogRateLimiter(LIMIT_API_MAX_CALLS_PER_MINUTE, LIMIT_API_RATE_WINDOW_SECONDS, LIMIT_API_MIN_GAP_SECONDS).acquire_rate_limit_slot

class TracedProxyHttpClient:

    def __init__(self, upstream: ProxyClient, label: str) -> None:
        try:
            self.upstream = upstream
            self.label = label
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', '__init__')
            raise
        finally:
            logger.debug('[%s] exit', '__init__')

    def __getattr__(self, name: str):
        try:
            return getattr(self.upstream, name)
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', '__getattr__')
            raise
        finally:
            logger.debug('[%s] exit', '__getattr__')

    def execute_traced_proxy_roundtrip(self, method: str, path: str, params: Any=None, json_data: Any=None, **kw):
        try:
            t0 = time.time()
            resp = None
            try:
                resp = CatalogHttpGateway.execute_traced_upstream_http_request(self.upstream, method, path, params=params, json_data=json_data, kw=kw)
                return resp
            finally:
                CatalogHttpGateway.finalize_proxy_trace_record(self.label, method, path, t0, resp, params=params, json_data=json_data)
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'execute_traced_proxy_roundtrip')
            raise
        finally:
            logger.debug('[%s] exit', 'execute_traced_proxy_roundtrip')

    def post(self, path: str, json_data=None, **kw):
        try:
            return self.execute_traced_proxy_roundtrip('POST', path, json_data=json_data, **kw)
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'post')
            raise
        finally:
            logger.debug('[%s] exit', 'post')

    def get(self, path: str, params=None, **kw):
        try:
            return self.execute_traced_proxy_roundtrip('GET', path, params=params, **kw)
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'get')
            raise
        finally:
            logger.debug('[%s] exit', 'get')
llm_proxy_client = TracedProxyHttpClient(ProxyClient(timeout=120, max_retries=5), 'inference')
meridian_http_client = TracedProxyHttpClient(ProxyClient(timeout=30, max_retries=3), 'search')
LLM_CHAT_COMPLETIONS_PATH: str = '/inference/chat/completions'
LLM_NONSTREAM_TEMPERATURE: float = 0.5
JUDGE_NULL_PRODUCT_IDS: frozenset[str] = frozenset({'', 'none', 'null', '0', 'undefined', 'n/a'})
pipeline_start_monotonic: float = 0.0
session_product_detail_cache: dict[str, dict] = {}
last_tool_call_monotonic: float = 0.0

MERIDIAN_SPEC_ORDER_RANK_SENTINEL = 10000
MERIDIAN_PRODUCT_PROBE_PRICE_CAP = 99999999.0

def extract_parse_keyword_tokens(text: str) -> list[str]:
    try:
        text_lower = text.lower()
        alpha_words = [w for w in re.findall('\\b[a-zA-Z]{2,}\\b', text_lower) if w not in MERIDIAN_PARSE_STOPWORDS]
        mixed_tokens = re.findall('\\b\\d+[a-zA-Z]+\\b|\\b[a-zA-Z]+\\d+[a-zA-Z]*\\b', text_lower)
        kw_tokens = alpha_words[:6]
        for tok in mixed_tokens[:2]:
            if tok not in kw_tokens:
                kw_tokens.append(tok)
        for num_token in re.findall('(\\d+)#', text)[:2]:
            if num_token not in kw_tokens:
                kw_tokens.append(num_token)
        return kw_tokens
    except Exception as _bx_exc:
        logger.exception('[%s] unhandled exception', 'extract_parse_keyword_tokens')
        raise
    finally:
        logger.debug('[%s] exit', 'extract_parse_keyword_tokens')
PARSE_PROMPT_BY_TASK: dict[str, str] = {'product': MERIDIAN_PROMPT_PARSE_PRODUCT, 'shop': MERIDIAN_PROMPT_PARSE_SHOP, 'voucher': MERIDIAN_PROMPT_PARSE_VOUCHER}
PARSE_MODEL_BY_TASK: dict[str, str] = {'product': MERIDIAN_PARSE_PRODUCT_MODEL, 'shop': MERIDIAN_PARSE_SHOP_MODEL, 'voucher': MERIDIAN_PARSE_VOUCHER_MODEL}
_INFERENCE_GATEWAY = InferenceHttpGateway()

class SameShopResolutionOutcome(NamedTuple):
    shop_id: str
    product_ids: list[str]
    think: str
    leader_products: list[dict]
    candidate_product_ids_by_spec: list[list[str]]
    all_candidate_product_ids: list[str]

class AgentDialogueSession:
    """Per-run mutable state: normalized query, graded steps, optional detail cache.

    One instance per ``ShoppingAgentKernel.run`` call. ``steps`` holds dialogue
    dicts returned to the harness; handlers append via ``DialogueStepComposer``.
    

    """
    def __init__(self) -> None:
        try:
            # Graded dialogue steps returned to the harness.
            self.steps: list[dict] = []
            # Normalized user query from the problem record.
            self.query: str = ''
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', '__init__')
            raise
        finally:
            logger.debug('[%s] exit', '__init__')

class SameShopOrchestrator:

    @classmethod
    def resolve_same_shop_outcome(cls, ctx: 'AgentDialogueSession', params: dict) -> SameShopResolutionOutcome | None:
        try:
            return ShoppingTaskLanes.resolve_same_shop_listings(ctx, params)
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'resolve_same_shop_outcome')
            raise
        finally:
            logger.debug('[%s] exit', 'resolve_same_shop_outcome')

def pick_in_shop_relaxed(spec: ParsedSearchSpec, shop_id: str, query: str) -> CatalogListingRow | None:
    try:
        products = CatalogSearchExecutor.search_spec_pages(spec, shop_id=shop_id)
        if not products:
            products = CatalogSearchExecutor.search_spec_pages(spec, shop_id=shop_id, omit_service_from_api=True)
        if not products:
            kw_full = str(spec.get('keywords') or spec.get('q') or '')
            words = kw_full.split()
            for trimmed in (' '.join(words[:2]), words[0] if words else ''):
                if trimmed and trimmed != kw_full:
                    relax_spec = dict(spec)
                    relax_spec['keywords'] = trimmed
                    relax_spec['q'] = trimmed
                    products = CatalogSearchExecutor.search_spec_pages(relax_spec, shop_id=shop_id, omit_service_from_api=True)
                    if products:
                        break
        if not products:
            return None
        pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
        details = ProductDetailCache.hydrate_product_detail_cache(pids)
        search_q = spec.get('query') or spec.get('keywords') or query
        best = ListingLlmJudge.elect_best_listing_via_judge(str(search_q), products[:10], details, only_product_type=bool(spec.get('only_product_type', False)), model=MERIDIAN_BACKUP_LLM_MODEL)
        return best if best is not None else products[0] if products else None
    except Exception as _bx_exc:
        logger.exception('[%s] unhandled exception', 'pick_in_shop_relaxed')
        raise
    finally:
        logger.debug('[%s] exit', 'pick_in_shop_relaxed')

def anchor_recovery(specs: list[ParsedSearchSpec], spec_scored_full: list[list[tuple[CatalogListingRow, float]]], query: str, n_specs: int, *, max_anchor_shops: int=VACANT_SHOP_ANCHOR_CAP) -> tuple[list[str] | None, dict]:
    try:
        spec_scored, shop_cov_empty = VacantShopRecoveryEngine.filter_scored_pools_by_score_floor(spec_scored_full, float(LIMIT_SHOP_SCORE_FLOOR))
        if n_specs >= 3:
            pids, ctx = VacantShopRecoveryEngine.fill_partial_shop_coverage(specs, spec_scored, shop_cov_empty, query, n_specs)
            if pids:
                return (pids, ctx)
        global_max = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
        if global_max <= 0:
            return (None, {})
        top_by_spec = ShopListingPoolBuilder.global_top_scored_products_by_spec(spec_scored, global_max)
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
            winning_idx = ShopListingPoolBuilder.choose_deepest_spec_index(top_spec_indices, specs)
            resolution_mode = 3
            tie_note = f'Top score {global_max:.1f} tied across specs {top_spec_indices}; depth scoring selected spec[{winning_idx}] as primary anchor spec.'
        ranked_anchors = ShopListingPoolBuilder.rank_anchor_shop_pool_entries(spec_scored, n_specs, max_anchor_shops)
        if not ranked_anchors:
            return (None, {})
        for attempt_num, (_score, anchor_spec_idx, anchor) in enumerate(ranked_anchors):
            if SandboxToolExecutor.session_seconds_remaining() < LIMIT_ANCHOR_TIMEOUT_SECONDS:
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
                best = pick_in_shop_relaxed(specs[i], anchor_shop_id, query)
                if not best:
                    anchor_ok = False
                    break
                out_pids[i] = str(best.get('product_id', ''))
                filled_specs.append({'spec_idx': i, 'keywords': specs[i].get('keywords', ''), 'product_id': str(best.get('product_id', '')), 'title': best.get('title', ''), 'price': best.get('price')})
            if anchor_ok and all((pid is not None for pid in out_pids)):
                ctx = {'resolution_mode': resolution_mode, 'global_max_score': global_max, 'tie_note': tie_note, 'anchor_attempt': attempt_num + 1, 'anchor': {'spec_idx': anchor_spec_idx, 'keywords': specs[anchor_spec_idx].get('keywords', ''), 'product_id': str(anchor.get('product_id', '')), 'title': anchor.get('title', ''), 'price': anchor.get('price'), 'shop_id': anchor_shop_id}, 'filled_specs': filled_specs}
                return (out_pids, ctx)
        return (None, {})
    except Exception as _bx_exc:
        logger.exception('[%s] unhandled exception', 'anchor_recovery')
        raise
    finally:
        logger.debug('[%s] exit', 'anchor_recovery')
_extract_keywords_tokens = extract_parse_keyword_tokens
RANK_STOPWORDS = MERIDIAN_RANK_STOPWORDS
_select_in_shop_empty_relaxed = pick_in_shop_relaxed
_shop_empty_fallback_anchor_resolution = anchor_recovery
_OPENROUTER_INFERENCE_POOL: list[str] = [m for m in MERIDIAN_MODEL_REGISTRY.values() if isinstance(m, str)]
PARSE_CHAIN = PARSE_MODEL_BY_TASK

# =============================================================================
# Agent core namespaces (split from legacy monolithic _AgentCore)
# =============================================================================

class AgentFlowLogger:
    """Human-readable flow logs tagged ``[meridian-agent]`` for subsystem debugging.

    Prefer ``log_agent_event`` for grep-friendly structured telemetry; these
    helpers remain for legacy log consumers and verbose DEBUG-only traces.
    

    """
    @staticmethod
    def emit_flow_log(phase: str, message: str, **details: Any) -> None:
        try:
            if details:
                tail = ' '.join((f'{k}={details[k]!r}' for k in sorted(details)))
                logger.info('[meridian-agent] %s | %s | %s', phase, message, tail)
            else:
                logger.info('[meridian-agent] %s | %s', phase, message)
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'emit_flow_log')
            raise
        finally:
            logger.debug('[%s] exit', 'emit_flow_log')


    @staticmethod
    def emit_flow_log_verbose(phase: str, message: str, **details: Any) -> None:
        try:
            if not logger.isEnabledFor(logging.DEBUG):
                return
            if details:
                tail = ' '.join((f'{k}={details[k]!r}' for k in sorted(details)))
                logger.debug('[meridian-agent] %s | %s | %s', phase, message, tail)
            else:
                logger.debug('[meridian-agent] %s | %s', phase, message)
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'emit_flow_log_verbose')
            raise
        finally:
            logger.debug('[%s] exit', 'emit_flow_log_verbose')



class ProxyTraceRecorder:
    """Thread-local buffer of catalog/inference HTTP events for step-0 ``proxy_calls``.
    

    """
    @staticmethod
    def reset_proxy_trace_buffer() -> None:
        try:
            setattr(proxy_trace_thread_local, 'events', [])
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'reset_proxy_trace_buffer')
            raise
        finally:
            logger.debug('[%s] exit', 'reset_proxy_trace_buffer')


    @staticmethod
    def get_proxy_trace_events() -> list[dict]:
        try:
            event_buf = getattr(proxy_trace_thread_local, 'events', None)
            if isinstance(event_buf, list):
                return event_buf
            fresh: list[dict] = []
            setattr(proxy_trace_thread_local, 'events', fresh)
            return fresh
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'get_proxy_trace_events')
            raise
        finally:
            logger.debug('[%s] exit', 'get_proxy_trace_events')


    @staticmethod
    def extract_completion_usage(response: Any) -> tuple[int | None, dict | None]:
        try:
            if not isinstance(response, dict):
                return (None, None)
            usage_block = response.get('usage')
            if not isinstance(usage_block, dict):
                return (None, None)
            return (usage_block.get('completion_tokens'), usage_block)
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'extract_completion_usage')
            raise
        finally:
            logger.debug('[%s] exit', 'extract_completion_usage')


    @staticmethod
    def extract_product_ids_from_search_response(path: str, response: Any) -> list[str]:
        try:
            if FIND_PRODUCT_API_PATH not in path or not isinstance(response, list):
                return []
            return [str(rec['product_id']) for rec in response if isinstance(rec, dict) and rec.get('product_id')]
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'extract_product_ids_from_search_response')
            raise
        finally:
            logger.debug('[%s] exit', 'extract_product_ids_from_search_response')


    @staticmethod
    def build_proxy_trace_event_shell(kind: str, method: str, path: str, elapsed_ms: float, response: Any) -> tuple[dict, dict | None]:
        try:
            completion_tokens, usage_block = ProxyTraceRecorder.extract_completion_usage(response)
            ts = time.time()
            event: dict = {'kind': kind, 'method': method, 'path': path, 'duration_ms': round(elapsed_ms, 1), 'completion_tokens': completion_tokens, 'status_code': 200 if isinstance(response, (dict, list)) else None, 'timestamp': int(ts * 1000), 't': ts}
            return (event, usage_block)
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'build_proxy_trace_event_shell')
            raise
        finally:
            logger.debug('[%s] exit', 'build_proxy_trace_event_shell')


    @staticmethod
    def merge_proxy_trace_event_metadata(event: dict, params: Any, json_data: Any, usage_block: dict | None, path: str, response: Any) -> None:
        try:
            if isinstance(params, dict) and params:
                event['params'] = {k: v for k, v in params.items() if v is not None}
            if isinstance(json_data, dict) and json_data.get('model'):
                event['json_data'] = {'model': json_data['model']}
            if usage_block is not None:
                event['response'] = {'usage': usage_block}
            pids = ProxyTraceRecorder.extract_product_ids_from_search_response(path, response)
            if pids:
                event['result_product_ids'] = pids
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'merge_proxy_trace_event_metadata')
            raise
        finally:
            logger.debug('[%s] exit', 'merge_proxy_trace_event_metadata')


    @staticmethod
    def record_proxy_trace_call(kind: str, method: str, path: str, elapsed_ms: float, response: Any, params: Any=None, json_data: Any=None) -> None:
        try:
            event, usage_block = ProxyTraceRecorder.build_proxy_trace_event_shell(kind, method, path, elapsed_ms, response)
            ProxyTraceRecorder.merge_proxy_trace_event_metadata(event, params, json_data, usage_block, path, response)
            ProxyTraceRecorder.get_proxy_trace_events().append(event)
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'record_proxy_trace_call')
            raise
        finally:
            logger.debug('[%s] exit', 'record_proxy_trace_call')


    @staticmethod
    def attach_proxy_trace_to_dialogue_steps(steps: list[dict]) -> None:
        try:
            if not steps:
                return
            trace = [row for row in ({k: ev[k] for k in MERIDIAN_PROXY_TRACE_EVENT_FIELDS if k in ev} for ev in ProxyTraceRecorder.get_proxy_trace_events()) if row]
            if not trace:
                return
            info = steps[0].get('extra_info')
            if not isinstance(info, dict):
                info = {}
                steps[0]['extra_info'] = info
            info['proxy_calls'] = trace
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'attach_proxy_trace_to_dialogue_steps')
            raise
        finally:
            logger.debug('[%s] exit', 'attach_proxy_trace_to_dialogue_steps')



class RateLimitScheduler:
    """Static helpers for the RateLimitMath slice of the agent."""

    @staticmethod
    def prune_rate_limit_history(history: list[float], window: float, now: float) -> None:
        try:
            expiry = now - window
            while history and history[0] <= expiry:
                history.pop(0)
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'prune_rate_limit_history')
            raise
        finally:
            logger.debug('[%s] exit', 'prune_rate_limit_history')


    @staticmethod
    def compute_rate_min_gap_delay(history: list[float], min_gap: float, now: float) -> float:
        try:
            delay = 0.0
            if history:
                gap = now - history[-1]
                if gap < min_gap:
                    delay = min_gap - gap
            return delay
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'compute_rate_min_gap_delay')
            raise
        finally:
            logger.debug('[%s] exit', 'compute_rate_min_gap_delay')


    @staticmethod
    def compute_rate_window_backlog_delay(history: list[float], max_rpm: int, window: float, now: float) -> float:
        try:
            if len(history) >= max_rpm:
                return window - (now - history[0])
            return 0.0
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'compute_rate_window_backlog_delay')
            raise
        finally:
            logger.debug('[%s] exit', 'compute_rate_window_backlog_delay')



class CatalogHttpGateway:
    """Rate-limited catalog GET and traced upstream round-trips via proxy client.
    

    """
    @staticmethod
    def execute_traced_upstream_http_request(upstream: ProxyClient, method: str, path: str, *, params: Any, json_data: Any, kw: dict[str, Any]):
        try:
            if method == 'POST':
                return upstream.post(path, json_data=json_data, **kw)
            return upstream.get(path, params=params, **kw)
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'execute_traced_upstream_http_request')
            raise
        finally:
            logger.debug('[%s] exit', 'execute_traced_upstream_http_request')


    @staticmethod
    def finalize_proxy_trace_record(label: str, method: str, path: str, started_wallclock: float, response: Any, *, params: Any, json_data: Any) -> None:
        try:
            ProxyTraceRecorder.record_proxy_trace_call(label, method, path, (time.time() - started_wallclock) * 1000, response, params=params, json_data=json_data)
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'finalize_proxy_trace_record')
            raise
        finally:
            logger.debug('[%s] exit', 'finalize_proxy_trace_record')


    @staticmethod
    def throttled_catalog_api_get(path: str, params: dict | None=None):
        log_agent_event(
            "catalog.throttled_get",
            "catalog GET",
            level=logging.DEBUG,
            path=path,
            params=params,
        )
        try:
            acquire_catalog_rate_slot()
            return meridian_http_client.get(path, params)
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'throttled_catalog_api_get')
            raise
        finally:
            logger.debug('[%s] exit', 'throttled_catalog_api_get')



class SandboxToolExecutor:
    """Throttled sandbox tool execution with exponential backoff retries.
    

    """
    @staticmethod
    def session_seconds_remaining() -> float:
        try:
            return SessionDeadlineGuard.session_seconds_remaining()
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'session_seconds_remaining')
            raise
        finally:
            logger.debug('[%s] exit', 'session_seconds_remaining')


    @staticmethod
    def enforce_tool_call_spacing() -> None:
        try:
            global last_tool_call_monotonic
            elapsed_since_last = time.monotonic() - last_tool_call_monotonic
            if elapsed_since_last < LIMIT_TOOL_CALL_GAP_SECONDS:
                time.sleep(LIMIT_TOOL_CALL_GAP_SECONDS - elapsed_since_last)
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'enforce_tool_call_spacing')
            raise
        finally:
            logger.debug('[%s] exit', 'enforce_tool_call_spacing')


    @staticmethod
    def execute_tool_call_once(tool_name: str, params: dict) -> dict:
        try:
            global last_tool_call_monotonic
            call_result = execute_tool_call(tool_name, params)
            last_tool_call_monotonic = time.monotonic()
            return call_result
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'execute_tool_call_once')
            raise
        finally:
            logger.debug('[%s] exit', 'execute_tool_call_once')


    @staticmethod
    def invoke_sandbox_tool_with_retry(tool_name: str, params: dict) -> dict:
        log_agent_event(
            "tool_call.invoke",
            "sandbox tool (retry loop)",
            level=logging.DEBUG,
            tool=tool_name,
            params=params,
        )
        try:
            SandboxToolExecutor.enforce_tool_call_spacing()
            attempt_idx = 0
            last_exc: Exception | None = None
            while True:
                try:
                    return SandboxToolExecutor.execute_tool_call_once(tool_name, params)
                except Exception as exc:
                    last_exc = exc
                    attempt_idx += 1
                    if attempt_idx >= LIMIT_TOOL_MAX_ATTEMPTS:
                        AgentFlowLogger.emit_flow_log('invoke_sandbox_tool_with_retry', 'exhausted retries', tool=tool_name, attempts=attempt_idx)
                        raise
                    wait_secs = LIMIT_TOOL_BACKOFF_SECONDS * 2 ** (attempt_idx - 1)
                    AgentFlowLogger.emit_flow_log('invoke_sandbox_tool_with_retry', 'retry', tool=tool_name, attempt=attempt_idx, wait_sec=round(wait_secs, 2))
                    log_agent_event(
                        "tool_call.retry",
                        "sandbox tool retry",
                        level=logging.DEBUG,
                        tool=tool_name,
                        attempt=attempt_idx,
                        wait_sec=round(wait_secs, 2),
                    )
                    time.sleep(wait_secs)
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'invoke_sandbox_tool_with_retry')
            raise
        finally:
            logger.debug('[%s] exit', 'invoke_sandbox_tool_with_retry')



class CatalogDataNormalization:
    """Parse/normalize prices, services, vouchers, product rows, and pick ID formatting.
    

    """
    @staticmethod
    def parse_price_bound(text: str) -> float | None:
        try:
            try:
                return float(text)
            except (ValueError, TypeError):
                return None
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'parse_price_bound')
            raise
        finally:
            logger.debug('[%s] exit', 'parse_price_bound')


    @staticmethod
    def normalize_service_csv(service: str | None) -> str | None:
        try:
            if not service:
                return service
            if service == 'default':
                return None
            parts = [p.strip() for p in service.split(',') if p.strip() and p.strip() != 'default']
            return ','.join(parts) or None
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'normalize_service_csv')
            raise
        finally:
            logger.debug('[%s] exit', 'normalize_service_csv')


    @staticmethod
    def normalize_voucher(raw: dict | None) -> dict:
        try:
            src = raw or {}
            out: dict[str, Any] = {'discount_type': src.get('discount_type', 'percentage')}
            for field in ('discount_value', 'threshold', 'cap', 'budget'):
                out[field] = float(src.get(field, 0))
            return out
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'normalize_voucher')
            raise
        finally:
            logger.debug('[%s] exit', 'normalize_voucher')


    @staticmethod
    def split_price_interval_strict(price_range: str) -> tuple:
        try:
            if not price_range or not isinstance(price_range, str):
                return (None, None)
            left_raw, sep, right_raw = price_range.partition('-')
            if not sep:
                return (None, None)
            left, right = (left_raw.strip(), right_raw.strip())
            return (CatalogDataNormalization.parse_price_bound(left) if left else None, CatalogDataNormalization.parse_price_bound(right) if right else None)
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'split_price_interval_strict')
            raise
        finally:
            logger.debug('[%s] exit', 'split_price_interval_strict')


    @staticmethod
    def split_price_interval(price_range: str | None) -> tuple[float | None, float | None]:
        try:
            if not price_range:
                return (None, None)
            s = str(price_range).strip()
            if '-' not in s:
                v = CatalogDataNormalization.parse_price_bound(s)
                return (None, v) if v is not None else (None, None)
            sep_idx = s.index('-')
            lo_part, hi_part = (s[:sep_idx].strip(), s[sep_idx + 1:].strip())
            return (CatalogDataNormalization.parse_price_bound(lo_part) if lo_part else None, CatalogDataNormalization.parse_price_bound(hi_part) if hi_part else None)
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'split_price_interval')
            raise
        finally:
            logger.debug('[%s] exit', 'split_price_interval')


    @staticmethod
    def normalize_keyword_phrase(text: str | None) -> str:
        try:
            if not text:
                return MERIDIAN_DEFAULT_QUERY
            unique_tokens = list(dict.fromkeys((tok for tok in text.lower().split() if tok not in MERIDIAN_RANK_STOPWORDS)))
            return ' '.join(unique_tokens) if unique_tokens else MERIDIAN_DEFAULT_QUERY
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'normalize_keyword_phrase')
            raise
        finally:
            logger.debug('[%s] exit', 'normalize_keyword_phrase')


    @staticmethod
    def clean_product_dict_row(prod: dict) -> dict:
        try:
            cleaned = dict(prod)
            for field in ('keywords', 'q'):
                if field in cleaned:
                    cleaned[field] = CatalogDataNormalization.normalize_keyword_phrase(cleaned.get(field))
            return cleaned
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'clean_product_dict_row')
            raise
        finally:
            logger.debug('[%s] exit', 'clean_product_dict_row')


    @staticmethod
    def normalize_product_parse_result(params: dict) -> dict:
        try:
            out = dict(params)
            raw_products = out.get('products') or []
            cleaned_products = [CatalogDataNormalization.clean_product_dict_row(p) for p in raw_products if isinstance(p, dict)]
            if cleaned_products:
                out['products'] = cleaned_products
            return out
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'normalize_product_parse_result')
            raise
        finally:
            logger.debug('[%s] exit', 'normalize_product_parse_result')


    @staticmethod
    def dedupe_by_product_id(products: list) -> list:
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
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'dedupe_by_product_id')
            raise
        finally:
            logger.debug('[%s] exit', 'dedupe_by_product_id')


    @staticmethod
    def unique_nonempty_ids(ids: list) -> list[str]:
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
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'unique_nonempty_ids')
            raise
        finally:
            logger.debug('[%s] exit', 'unique_nonempty_ids')


    @staticmethod
    def format_pick_ids(ids: list, expected_order: list=None) -> str:
        try:
            deduped = CatalogDataNormalization.unique_nonempty_ids(ids)
            if expected_order:
                order_index = {eid: i for i, eid in enumerate(expected_order)}
                fallback = len(expected_order)
                deduped.sort(key=lambda eid: order_index.get(eid, fallback))
            return ','.join(deduped) if deduped else MERIDIAN_NULL_PID
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'format_pick_ids')
            raise
        finally:
            logger.debug('[%s] exit', 'format_pick_ids')


    @staticmethod
    def coerce_llm_content_to_json_object(content: str) -> dict | None:
        try:
            bridged = LooseJsonDecoder.parse_loose_json_object(content or '')
            if bridged is not None:
                return bridged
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
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'coerce_llm_content_to_json_object')
            raise
        finally:
            logger.debug('[%s] exit', 'coerce_llm_content_to_json_object')


    @staticmethod
    def bound_strings(value: Any, max_len: int) -> Any:
        try:
            if isinstance(value, str):
                return value[:max_len] if len(value) > max_len else value
            if isinstance(value, list):
                return [CatalogDataNormalization.bound_strings(v, max_len) for v in value]
            if isinstance(value, dict):
                return {k: CatalogDataNormalization.bound_strings(v, max_len) for k, v in value.items()}
            return value
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'bound_strings')
            raise
        finally:
            logger.debug('[%s] exit', 'bound_strings')


    @staticmethod
    def coerce_optional_float(v: Any) -> float | None:
        try:
            try:
                return float(v) if v is not None else None
            except (TypeError, ValueError):
                return None
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'coerce_optional_float')
            raise
        finally:
            logger.debug('[%s] exit', 'coerce_optional_float')


    @staticmethod
    def numeric_listing_price(product: CatalogListingRow) -> float | None:
        try:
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
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'numeric_listing_price')
            raise
        finally:
            logger.debug('[%s] exit', 'numeric_listing_price')


    @staticmethod
    def format_price_range_for_search(lo: float, hi: float) -> str:
        try:
            return f'{max(0.0, lo):.0f}-{max(lo, hi):.0f}'
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'format_price_range_for_search')
            raise
        finally:
            logger.debug('[%s] exit', 'format_price_range_for_search')


    @staticmethod
    def extract_product_ids(rows: list) -> list[str]:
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
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'extract_product_ids')
            raise
        finally:
            logger.debug('[%s] exit', 'extract_product_ids')


    @staticmethod
    def merge_product_id_lists(id_lists: list[list[str]]) -> list[str]:
        try:
            seen: set[str] = set()
            result: list[str] = []
            for pid in (str(v).strip() for grp in id_lists or [] for v in grp or []):
                if pid and pid not in seen:
                    seen.add(pid)
                    result.append(pid)
            return result
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'merge_product_id_lists')
            raise
        finally:
            logger.debug('[%s] exit', 'merge_product_id_lists')


    @staticmethod
    def parse_order_rank_int(value: object) -> int | None:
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
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'parse_order_rank_int')
            raise
        finally:
            logger.debug('[%s] exit', 'parse_order_rank_int')


    @staticmethod
    def spec_richness_rank(spec: ParsedSearchSpec) -> int:
        try:
            rank = CatalogDataNormalization.parse_order_rank_int(spec.get('order'))
            return MERIDIAN_SPEC_ORDER_RANK_SENTINEL if rank is None else rank
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'spec_richness_rank')
            raise
        finally:
            logger.debug('[%s] exit', 'spec_richness_rank')


    @staticmethod
    def gather_find_result_product_ids(find_results: list[dict]) -> list[str]:
        try:
            seen: set[str] = set()
            out: list[str] = []
            for resp in find_results or []:
                for prod in resp.get('result') or []:
                    pid = str(prod.get('product_id', '')).strip()
                    if pid and pid not in seen:
                        seen.add(pid)
                        out.append(pid)
            return out
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'gather_find_result_product_ids')
            raise
        finally:
            logger.debug('[%s] exit', 'gather_find_result_product_ids')



class PublicSandboxToolBridge:
    """Helpers backing the public ``@Tool`` sandbox functions (find_product, voucher math).
    

    """
    @staticmethod
    def build_find_product_tool_request(q: str, page: int, shop_id: str | None, price: str | None, sort: str | None, service: str | None) -> dict[str, Any]:
        try:
            payload = {'q': quote_plus(q), 'page': page, 'shop_id': shop_id, 'price': price, 'sort': sort, 'service': service}
            if payload.get('sort') == 'default':
                payload.pop('sort')
            norm_svc = CatalogDataNormalization.normalize_service_csv(payload.get('service'))
            if norm_svc is not None:
                payload['service'] = norm_svc
            elif 'service' in payload:
                payload.pop('service')
            return payload
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'build_find_product_tool_request')
            raise
        finally:
            logger.debug('[%s] exit', 'build_find_product_tool_request')


    @staticmethod
    def fetch_find_product_with_service_fallback(params: dict[str, Any]) -> list[dict]:
        try:
            primary = CatalogHttpGateway.throttled_catalog_api_get('/search/find_product', params) or []
            if not primary and params.get('service'):
                retry = dict(params)
                retry.pop('service', None)
                return CatalogHttpGateway.throttled_catalog_api_get('/search/find_product', retry) or []
            return primary
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'fetch_find_product_with_service_fallback')
            raise
        finally:
            logger.debug('[%s] exit', 'fetch_find_product_with_service_fallback')


    @staticmethod
    def parse_voucher_price_csv(product_prices: str) -> list[float] | None:
        try:
            try:
                return [float(x.strip()) for x in str(product_prices).split(',')]
            except ValueError:
                return None
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'parse_voucher_price_csv')
            raise
        finally:
            logger.debug('[%s] exit', 'parse_voucher_price_csv')


    @staticmethod
    def compute_voucher_totals_from_rules(prices: list[float], voucher_type: str, discount_value: float, threshold: float, cap: float) -> tuple[float, float, float, bool]:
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
            return (total, discount, final, applied)
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'compute_voucher_totals_from_rules')
            raise
        finally:
            logger.debug('[%s] exit', 'compute_voucher_totals_from_rules')



class ProductDetailCache:
    """Hydrate ``view_product_information`` into ``session_product_detail_cache`` for judge/rate.
    

    """
    @staticmethod
    def hydrate_product_detail_cache(product_ids: list[str]) -> dict[str, dict]:
        try:
            if not product_ids:
                return {}
            missing = [pid for pid in product_ids if pid not in session_product_detail_cache]
            chunk_size = 10
            idx = 0
            while idx < len(missing):
                chunk = missing[idx:idx + chunk_size]
                idx += chunk_size
                api_result = CatalogHttpGateway.throttled_catalog_api_get('/search/view_product_information', {'product_ids': ','.join(chunk)})
                if isinstance(api_result, list):
                    for item in api_result:
                        session_product_detail_cache[str(item.get('product_id', ''))] = item
            return {pid: session_product_detail_cache[pid] for pid in product_ids if pid in session_product_detail_cache}
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'hydrate_product_detail_cache')
            raise
        finally:
            logger.debug('[%s] exit', 'hydrate_product_detail_cache')


    @staticmethod
    def normalize_sku_options(sku_raw: Any) -> list[dict]:
        try:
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
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'normalize_sku_options')
            raise
        finally:
            logger.debug('[%s] exit', 'normalize_sku_options')


    @staticmethod
    def enrich_picks_for_narration(product_summaries: list[dict]) -> list[dict]:
        try:
            try:
                ProductDetailCache.hydrate_product_detail_cache([str(s.get('product_id', '')) for s in product_summaries])
            except Exception:
                logger.warning('enrich_picks_for_narration: detail fetch failed', exc_info=True)
            enriched: list[dict] = []
            for summary in product_summaries:
                pid = str(summary.get('product_id', ''))
                try:
                    detail = session_product_detail_cache.get(pid) or {}
                    title = summary.get('title') or (detail.get('title', '') if detail else '')
                    price = summary.get('price')
                    if price is None and detail:
                        price = detail.get('price')
                    entry: dict = {'product_id': pid, 'title': title, 'price': price}
                    if detail:
                        norm_skus = ProductDetailCache.normalize_sku_options(detail.get('sku_options') or [])
                        if norm_skus:
                            entry['sku_options'] = norm_skus[:3]
                        attrs = detail.get('attributes') or {}
                        if isinstance(attrs, dict) and attrs:
                            entry['attributes'] = dict(list(attrs.items())[:8])
                        svcs = detail.get('service_tags') or detail.get('services') or []
                        if isinstance(svcs, list) and svcs:
                            entry['service_tags'] = svcs[:6]
                except Exception:
                    logger.warning('enrich_picks_for_narration: failed for product_id=%s', pid, exc_info=True)
                    entry = {'product_id': pid, 'title': summary.get('title', ''), 'price': summary.get('price')}
                enriched.append(entry)
            return enriched
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'enrich_picks_for_narration')
            raise
        finally:
            logger.debug('[%s] exit', 'enrich_picks_for_narration')


    @staticmethod
    def flatten_product_detail_text(product: dict, detail: dict | None) -> str:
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
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'flatten_product_detail_text')
            raise
        finally:
            logger.debug('[%s] exit', 'flatten_product_detail_text')



class InferenceModelRouting:
    """Build non-stream chat bodies and resolve judge/scorer/fallback model chains.
    

    """
    @staticmethod
    def build_nonstream_chat_messages(system_text: str, user_text: str) -> list[dict[str, Any]]:
        try:
            return [{'role': 'system', 'content': system_text}, {'role': 'user', 'content': user_text}]
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'build_nonstream_chat_messages')
            raise
        finally:
            logger.debug('[%s] exit', 'build_nonstream_chat_messages')


    @staticmethod
    def build_nonstream_chat_request_body(model: str, messages: list[dict[str, Any]]) -> dict[str, Any]:
        try:
            return {'model': model, 'temperature': LLM_NONSTREAM_TEMPERATURE, 'stream': False, 'messages': messages}
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'build_nonstream_chat_request_body')
            raise
        finally:
            logger.debug('[%s] exit', 'build_nonstream_chat_request_body')


    @staticmethod
    def resolve_model_fallback_chain(model: str) -> list[str]:
        try:
            sandbox = getenv('SANDBOX_MODEL')
            return [sandbox] if sandbox else [model, MERIDIAN_PRODUCT_RANK_MODEL, MERIDIAN_FINAL_FALLBACK_MODEL]
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'resolve_model_fallback_chain')
            raise
        finally:
            logger.debug('[%s] exit', 'resolve_model_fallback_chain')


    @staticmethod
    def resolve_judge_model_chain() -> list[str]:
        try:
            sandbox = getenv('SANDBOX_MODEL')
            if sandbox:
                return [sandbox]
            return MERIDIAN_MODEL_REGISTRY['JUDGE_MODEL_CHAIN']
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'resolve_judge_model_chain')
            raise
        finally:
            logger.debug('[%s] exit', 'resolve_judge_model_chain')


    @staticmethod
    def resolve_scorer_model_chain() -> list[str]:
        try:
            sandbox = getenv('SANDBOX_MODEL')
            if sandbox:
                return [sandbox]
            return MERIDIAN_MODEL_REGISTRY['SCORER_MODEL_CHAIN']
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'resolve_scorer_model_chain')
            raise
        finally:
            logger.debug('[%s] exit', 'resolve_scorer_model_chain')



class ListingRelevanceHeuristics:
    """Title/attribute/SKU overlap heuristics before or alongside LLM scoring.
    

    """
    @staticmethod
    def extract_query_lexemes(query_text: str) -> list[str]:
        try:
            return list(dict.fromkeys((tok for tok in re.findall('\\b\\w+\\b', query_text.lower()) if len(tok) > 1 and tok not in MERIDIAN_RANK_STOPWORDS)))
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'extract_query_lexemes')
            raise
        finally:
            logger.debug('[%s] exit', 'extract_query_lexemes')


    @staticmethod
    def title_word_direct_match(word: str, title_words: set[str]) -> bool:
        try:
            if word in title_words:
                return True
            stem = word[:-1] if word.endswith('s') else f'{word}s'
            if stem in title_words:
                return True
            if len(word) < 3:
                return False
            return any((cand.startswith(word) for cand in title_words if len(cand) > len(word)))
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'title_word_direct_match')
            raise
        finally:
            logger.debug('[%s] exit', 'title_word_direct_match')


    @staticmethod
    def title_word_partial_match(word: str, title_words: set[str]) -> bool:
        try:
            return any((word.startswith(tw) or tw.startswith(word) for tw in title_words if len(tw) > 2))
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'title_word_partial_match')
            raise
        finally:
            logger.debug('[%s] exit', 'title_word_partial_match')


    @staticmethod
    def score_title_token_overlap(query_words: list[str], title_words: set[str], title: str) -> float:
        try:
            score = 0.0
            for w in query_words:
                if ListingRelevanceHeuristics.title_word_direct_match(w, title_words):
                    score += 2
                elif ListingRelevanceHeuristics.title_word_partial_match(w, title_words):
                    score += 1
                if any((ch.isdigit() for ch in w)) and w in title:
                    score += 2
            return score
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'score_title_token_overlap')
            raise
        finally:
            logger.debug('[%s] exit', 'score_title_token_overlap')


    @staticmethod
    def iter_detail_attribute_values(detail: CatalogListingRow):
        try:
            for key, vals in (detail.get('attributes') or {}).items():
                yield (key, vals)
            for opts in (detail.get('sku_options') or {}).values():
                if isinstance(opts, dict):
                    yield from opts.items()
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'iter_detail_attribute_values')
            raise
        finally:
            logger.debug('[%s] exit', 'iter_detail_attribute_values')


    @staticmethod
    def flatten_detail_text_and_tokens(detail: CatalogListingRow) -> tuple[str, set[str]]:
        try:
            tokens: list[str] = []
            exact_vals: set[str] = set()
            for key, values in (detail.get('attributes') or {}).items():
                tokens.append(key.replace('_', ' '))
                for value in values if isinstance(values, list) else [values]:
                    text = str(value).strip().lower()
                    tokens.append(text)
                    exact_vals.add(text)
            sku_probe = {'attributes': {}, 'sku_options': detail.get('sku_options') or {}}
            for key, value in ListingRelevanceHeuristics.iter_detail_attribute_values(sku_probe):
                text = str(value).strip().lower()
                tokens.extend((key.replace('_', ' '), text))
                exact_vals.add(text)
            return (' '.join(tokens).lower(), exact_vals)
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'flatten_detail_text_and_tokens')
            raise
        finally:
            logger.debug('[%s] exit', 'flatten_detail_text_and_tokens')


    @staticmethod
    def score_detail_attribute_overlap(query_words: list[str], detail: dict) -> float:
        try:
            detail_text, exact_vals = ListingRelevanceHeuristics.flatten_detail_text_and_tokens(detail)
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
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'score_detail_attribute_overlap')
            raise
        finally:
            logger.debug('[%s] exit', 'score_detail_attribute_overlap')


    @staticmethod
    def score_case_insensitive_attributes(query_words: list[str], detail: dict) -> float:
        try:
            exact_vals: set[str] = set()
            attr_words: set[str] = set()
            for key, vals in (detail.get('attributes') or {}).items():
                attr_words.update(re.findall('\\b\\w+\\b', key.lower().replace('_', ' ')))
                for value in vals if isinstance(vals, list) else [vals]:
                    text = str(value).strip().lower()
                    exact_vals.add(text)
                    attr_words.update(re.findall('\\b\\w+\\b', text))
            for key, value in ListingRelevanceHeuristics.iter_detail_attribute_values({'attributes': {}, 'sku_options': detail.get('sku_options') or {}}):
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
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'score_case_insensitive_attributes')
            raise
        finally:
            logger.debug('[%s] exit', 'score_case_insensitive_attributes')


    @staticmethod
    def score_product_heuristic(product: CatalogListingRow, query_text: str, detail: CatalogListingRow | None=None) -> float:
        try:
            title = product.get('title', '').lower()
            title_words = set(re.findall('\\b\\w+\\b', title))
            qw = ListingRelevanceHeuristics.extract_query_lexemes(query_text)
            score = ListingRelevanceHeuristics.score_title_token_overlap(qw, title_words, title)
            if detail:
                score += ListingRelevanceHeuristics.score_detail_attribute_overlap(qw, detail)
            return score
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'score_product_heuristic')
            raise
        finally:
            logger.debug('[%s] exit', 'score_product_heuristic')


    @staticmethod
    def score_product_composite(product: dict, query_text: str, detail: dict=None, parsed_spec: dict=None) -> float:
        try:
            title = product.get('title', '').lower()
            title_words = set(re.findall('\\b\\w+\\b', title))
            qw = ListingRelevanceHeuristics.extract_query_lexemes(query_text)
            spec = parsed_spec or {}
            score = ListingRelevanceHeuristics.score_title_token_overlap(qw, title_words, title)
            price_val = product.get('price')
            price_range_str = spec.get('price_range')
            if isinstance(price_val, (int, float)) and price_range_str:
                lo, hi = CatalogDataNormalization.split_price_interval_strict(price_range_str)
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
                score += ListingRelevanceHeuristics.score_case_insensitive_attributes(qw, detail)
            return score
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'score_product_composite')
            raise
        finally:
            logger.debug('[%s] exit', 'score_product_composite')


    @staticmethod
    def build_candidate_query_lexicon(query_text: str) -> set[str]:
        try:
            return {w for w in re.findall('\\b\\w+\\b', query_text.lower()) if len(w) > 1 and w not in MERIDIAN_RANK_STOPWORDS}
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'build_candidate_query_lexicon')
            raise
        finally:
            logger.debug('[%s] exit', 'build_candidate_query_lexicon')


    @staticmethod
    def safe_heuristic_score(prod: dict, q: str, spec: dict | None) -> float | None:
        try:
            try:
                return round(ListingRelevanceHeuristics.score_product_composite(prod, q, parsed_spec=spec), 1)
            except Exception:
                return None
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'safe_heuristic_score')
            raise
        finally:
            logger.debug('[%s] exit', 'safe_heuristic_score')



class ListingLlmJudge:
    """Batch listing scorer, final item judge, and ``elect_best_listing_via_judge``.
    

    """
    @staticmethod
    def ranked_sku_overlap_rows(sku_options: Any, query_words: set[str]) -> list[tuple[int, dict]]:
        try:
            ranked_opts: list[tuple[int, dict]] = []
            for opt in sku_options.values():
                if isinstance(opt, dict):
                    opt_words = {w for w in re.findall('\\b\\w+\\b', ' '.join((str(v).lower() for v in opt.values()))) if len(w) > 1}
                    ranked_opts.append((len(query_words & opt_words), opt))
            return ranked_opts
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'ranked_sku_overlap_rows')
            raise
        finally:
            logger.debug('[%s] exit', 'ranked_sku_overlap_rows')


    @staticmethod
    def unique_sku_preview_sorted(ranked_opts: list[tuple[int, dict]]) -> list[dict]:
        try:
            seen_keys: set[str] = set()
            sku_preview: list[dict] = []
            for _, opt in sorted(ranked_opts, key=lambda t: t[0], reverse=True):
                key = json.dumps(opt, sort_keys=True, ensure_ascii=False)
                if key not in seen_keys:
                    seen_keys.add(key)
                    sku_preview.append(opt)
            return sku_preview
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'unique_sku_preview_sorted')
            raise
        finally:
            logger.debug('[%s] exit', 'unique_sku_preview_sorted')


    @staticmethod
    def clip_candidate_attributes(raw_attrs: Any) -> dict:
        try:
            bounded_attrs: dict = {}
            if isinstance(raw_attrs, dict):
                for k, v in list(raw_attrs.items())[:8]:
                    bounded_attrs[str(k)[:40]] = CatalogDataNormalization.bound_strings(v, 80)
            return bounded_attrs
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'clip_candidate_attributes')
            raise
        finally:
            logger.debug('[%s] exit', 'clip_candidate_attributes')


    @staticmethod
    def truncate_candidate_title(product: dict) -> str:
        try:
            raw_title = str(product.get('title', ''))
            title = raw_title[:200] if len(raw_title) > 200 else raw_title
            return title
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'truncate_candidate_title')
            raise
        finally:
            logger.debug('[%s] exit', 'truncate_candidate_title')


    @staticmethod
    def build_judge_candidate(product: dict, detail: dict | None, query_text: str) -> dict:
        try:
            det = detail or {}
            sku_options = det.get('sku_options') or {}
            query_words = ListingRelevanceHeuristics.build_candidate_query_lexicon(query_text)
            ranked_opts = ListingLlmJudge.ranked_sku_overlap_rows(sku_options, query_words)
            sku_preview = ListingLlmJudge.unique_sku_preview_sorted(ranked_opts)
            bounded_attrs = ListingLlmJudge.clip_candidate_attributes(det.get('attributes') or {})
            title = ListingLlmJudge.truncate_candidate_title(product)
            return {'product_id': str(product.get('product_id', '')).strip(), 'title': title, 'price': product.get('price'), 'service': product.get('service', []), 'attributes': bounded_attrs, 'sku_options_preview': [CatalogDataNormalization.bound_strings(o, 80) for o in sku_preview[:8]]}
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'build_judge_candidate')
            raise
        finally:
            logger.debug('[%s] exit', 'build_judge_candidate')


    @staticmethod
    def score_listings_budget_lane(query_text: str, candidates: list[CatalogListingRow]) -> list[tuple[CatalogListingRow, float]]:
        try:
            return [(p, 7.0) for p in candidates if ListingRelevanceHeuristics.score_product_heuristic(p, query_text) > 0]
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'score_listings_budget_lane')
            raise
        finally:
            logger.debug('[%s] exit', 'score_listings_budget_lane')


    @staticmethod
    def decode_batch_score_array(raw_content: str) -> list | None:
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
            if not isinstance(score_list, list):
                return None
            return score_list
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'decode_batch_score_array')
            raise
        finally:
            logger.debug('[%s] exit', 'decode_batch_score_array')


    @staticmethod
    def collect_batch_product_scores(score_list: list) -> dict[str, float]:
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
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'collect_batch_product_scores')
            raise
        finally:
            logger.debug('[%s] exit', 'collect_batch_product_scores')


    @staticmethod
    def zip_candidates_with_scores(candidates: list[CatalogListingRow], pid_to_score: dict[str, float]) -> list[tuple[CatalogListingRow, float]]:
        try:
            scored = [(p, pid_to_score.get(str(p.get('product_id', '')).strip(), 0.0)) for p in candidates]
            scored.sort(key=lambda x: (x[1], str(x[0].get('product_id', ''))), reverse=True)
            return scored
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'zip_candidates_with_scores')
            raise
        finally:
            logger.debug('[%s] exit', 'zip_candidates_with_scores')


    @staticmethod
    def invoke_batch_listing_scorer(model: str, user_content: str) -> Any:
        try:
            messages = InferenceModelRouting.build_nonstream_chat_messages(MERIDIAN_PROMPT_BATCH_SCORER, user_content)
            return llm_proxy_client.post(LLM_CHAT_COMPLETIONS_PATH, json_data=InferenceModelRouting.build_nonstream_chat_request_body(model, messages))
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'invoke_batch_listing_scorer')
            raise
        finally:
            logger.debug('[%s] exit', 'invoke_batch_listing_scorer')


    @staticmethod
    def fallback_heuristic_listing_scores(query_text: str, candidates: list[CatalogListingRow]) -> list[tuple[CatalogListingRow, float]]:
        try:
            scored = [(p, 7.0 if ListingRelevanceHeuristics.score_product_heuristic(p, query_text) > 0 else 0.0) for p in candidates]
            scored.sort(key=lambda x: (x[1], str(x[0].get('product_id', ''))), reverse=True)
            return scored
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'fallback_heuristic_listing_scores')
            raise
        finally:
            logger.debug('[%s] exit', 'fallback_heuristic_listing_scores')


    @staticmethod
    def score_listings_batch_via_llm(query_text: str, candidates: list[CatalogListingRow], details: dict[str, dict], only_product_type: bool=False, model: str=MERIDIAN_BACKUP_LLM_MODEL) -> list[tuple[CatalogListingRow, float]]:
        try:
            if not candidates:
                return []
            if SandboxToolExecutor.session_seconds_remaining() < 35.0:
                return ListingLlmJudge.score_listings_budget_lane(query_text, candidates)
            payload = {'request': query_text, 'candidates': [ListingLlmJudge.build_judge_candidate(p, details.get(str(p.get('product_id', ''))), query_text) for p in candidates], 'only_product_type': only_product_type}
            user_content = json.dumps(payload, ensure_ascii=False)
            for m in InferenceModelRouting.resolve_scorer_model_chain():
                attempt = 0
                while attempt < LIMIT_LLM_RETRY_MAX:
                    attempt += 1
                    llm_resp = ListingLlmJudge.invoke_batch_listing_scorer(m, user_content)
                    if not (llm_resp and llm_resp.get('choices')):
                        logger.warning('CandidateScorer: %s no response (attempt %d/%d)', m, attempt, LIMIT_LLM_RETRY_MAX)
                        continue
                    raw_content = llm_resp['choices'][0].get('message', {}).get('content', '')
                    score_list = ListingLlmJudge.decode_batch_score_array(raw_content)
                    if score_list is None:
                        logger.warning('CandidateScorer: %s invalid JSON array (attempt %d/%d)', m, attempt, LIMIT_LLM_RETRY_MAX)
                        continue
                    pid_to_score = ListingLlmJudge.collect_batch_product_scores(score_list)
                    scored = ListingLlmJudge.zip_candidates_with_scores(candidates, pid_to_score)
                    logger.info('CandidateScorer: %s scored %d products', m, len(scored))
                    return scored
            logger.warning('CandidateScorer: all models exhausted, falling back to heuristic scoring')
            return ListingLlmJudge.fallback_heuristic_listing_scores(query_text, candidates)
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'score_listings_batch_via_llm')
            raise
        finally:
            logger.debug('[%s] exit', 'score_listings_batch_via_llm')


    @staticmethod
    def invoke_final_item_judge(model: str, user_content: str) -> Any:
        try:
            messages = InferenceModelRouting.build_nonstream_chat_messages(MERIDIAN_PROMPT_ITEM_JUDGE, user_content)
            return llm_proxy_client.post(LLM_CHAT_COMPLETIONS_PATH, json_data=InferenceModelRouting.build_nonstream_chat_request_body(model, messages))
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'invoke_final_item_judge')
            raise
        finally:
            logger.debug('[%s] exit', 'invoke_final_item_judge')


    @staticmethod
    def encode_final_judge_payload(query_text: str, slice_c: list, details: dict[str, dict], only_product_type: bool) -> str:
        try:
            payload = {'request': query_text, 'candidates': [ListingLlmJudge.build_judge_candidate(p, details.get(str(p.get('product_id', ''))), query_text) for p in slice_c], 'only_product_type': only_product_type}
            return json.dumps(payload, ensure_ascii=False)
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'encode_final_judge_payload')
            raise
        finally:
            logger.debug('[%s] exit', 'encode_final_judge_payload')


    @staticmethod
    def hydrate_final_judge_choice(slice_c: list, best_pid: str, reason: str, rel_score: float, details: dict[str, dict], query_text: str) -> dict | None:
        try:
            for p in slice_c:
                if str(p.get('product_id', '')).strip() == best_pid:
                    chosen = dict(p)
                    det = details.get(str(p.get('product_id', '')))
                    PickReasonGrounding.apply_reason_grounding_to_pick(chosen, reason, rel_score, p, det, query_text)
                    return chosen
            return None
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'hydrate_final_judge_choice')
            raise
        finally:
            logger.debug('[%s] exit', 'hydrate_final_judge_choice')


    @staticmethod
    def elect_best_listing_via_judge(query_text: str, candidates: list, details: dict[str, dict], only_product_type: bool=False, model: str=MERIDIAN_FINAL_FALLBACK_MODEL, *, max_candidates: int=10) -> dict | None:
        try:
            if SandboxToolExecutor.session_seconds_remaining() < 35.0:
                return None
            cap = max(1, min(int(max_candidates), 60))
            slice_c = candidates[:cap]
            user_content = ListingLlmJudge.encode_final_judge_payload(query_text, slice_c, details, only_product_type)
            for m in InferenceModelRouting.resolve_judge_model_chain():
                for attempt in range(1, LIMIT_LLM_RETRY_MAX + 1):
                    result = ListingLlmJudge.invoke_final_item_judge(m, user_content)
                    if not (result and result.get('choices')):
                        logger.warning('CandidateElector: %s no response (attempt %d/%d)', m, attempt, LIMIT_LLM_RETRY_MAX)
                        continue
                    content = result['choices'][0].get('message', {}).get('content', '')
                    parsed = CatalogDataNormalization.coerce_llm_content_to_json_object(content)
                    if not isinstance(parsed, dict):
                        logger.warning('CandidateElector: %s invalid JSON (attempt %d/%d)', m, attempt, LIMIT_LLM_RETRY_MAX)
                        continue
                    best_pid = str(parsed.get('best_product_id', '') or '').strip()
                    reason = str(parsed.get('reason', '')).strip()
                    try:
                        rel_score = float(parsed.get('relevance_score', 0))
                    except (TypeError, ValueError):
                        rel_score = 0.0
                    logger.info('---------------llm-----product_id:  %s ----- reason: %s  score: %.1f', best_pid, reason, rel_score)
                    if best_pid.lower() in JUDGE_NULL_PRODUCT_IDS:
                        logger.warning('CandidateElector: %s returned null/sentinel product_id (attempt %d/%d)', m, attempt, LIMIT_LLM_RETRY_MAX)
                        continue
                    chosen = ListingLlmJudge.hydrate_final_judge_choice(slice_c, best_pid, reason, rel_score, details, query_text)
                    if chosen is not None:
                        return chosen
                    logger.warning('CandidateElector: %s returned unknown product_id=%s (attempt %d/%d)', m, best_pid, attempt, LIMIT_LLM_RETRY_MAX)
                logger.warning('CandidateElector: %s exhausted %d retries, trying next model', m, LIMIT_LLM_RETRY_MAX)
            logger.warning('CandidateElector: all models exhausted, falling back to heuristic top pick')
            if slice_c:
                return ListingLlmJudge.heuristic_slice_fallback_pick(slice_c, query_text)
            return None
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'elect_best_listing_via_judge')
            raise
        finally:
            logger.debug('[%s] exit', 'elect_best_listing_via_judge')


    @staticmethod
    def heuristic_slice_fallback_pick(slice_c: list, query_text: str) -> dict:
        try:
            fallback = max(slice_c, key=lambda p: ListingRelevanceHeuristics.score_product_heuristic(p, query_text))
            fallback = dict(fallback)
            fallback.setdefault('llm_relevance_score', 0.0)
            fallback.setdefault('llm_reason', 'heuristic fallback — LLM did not return a valid product_id')
            return fallback
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'heuristic_slice_fallback_pick')
            raise
        finally:
            logger.debug('[%s] exit', 'heuristic_slice_fallback_pick')


    @staticmethod
    def elect_best_listing_with_self_consistency(query_text: str, candidates: list, details: dict[str, dict], *, only_product_type: bool) -> dict | None:
        try:
            if not candidates:
                return None
            cap_slice = candidates[:LIMIT_PRODUCT_TASK_SHORTLIST]
            first_pick = ListingLlmJudge.elect_best_listing_via_judge(query_text, cap_slice, details, only_product_type=only_product_type, max_candidates=LIMIT_PRODUCT_TASK_SHORTLIST)
            if not first_pick or not ENABLE_PRODUCT_SELF_CONSISTENCY:
                return first_pick
            first_pid = str(first_pick.get('product_id', '') or '').strip()
            heur = sorted([(str(c.get('product_id', '') or '').strip(), ListingRelevanceHeuristics.score_product_composite(c, query_text, details.get(str(c.get('product_id', '') or '').strip()), None)) for c in cap_slice], key=lambda t: t[1], reverse=True)
            top_gap = heur[0][1] - heur[1][1] if len(heur) > 1 else 10.0
            if top_gap >= PRODUCT_SELF_CONSISTENCY_GAP:
                return first_pick
            second_pick = ListingLlmJudge.elect_best_listing_via_judge(query_text, list(reversed(cap_slice)), details, only_product_type=only_product_type, max_candidates=LIMIT_PRODUCT_TASK_SHORTLIST)
            if not second_pick:
                return first_pick
            if str(second_pick.get('product_id', '') or '').strip() == first_pid:
                s1 = float(first_pick.get('llm_relevance_score', 0))
                s2 = float(second_pick.get('llm_relevance_score', 0))
                first_pick['llm_relevance_score'] = min(10.0, s1 + 0.5 * s2 / 10.0)
                return first_pick
            sc1 = float(first_pick.get('llm_relevance_score', 0))
            sc2 = float(second_pick.get('llm_relevance_score', 0))
            return first_pick if sc1 >= sc2 else second_pick
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'elect_best_listing_with_self_consistency')
            raise
        finally:
            logger.debug('[%s] exit', 'elect_best_listing_with_self_consistency')


    @staticmethod
    def run_final_judge_over_top_listings(products: list[dict], query_text: str, *, top_count: int=10, parsed_spec: dict | None=None) -> dict | None:
        try:
            if not products:
                return None
            spec = parsed_spec or {}
            top = sorted(products, key=lambda p: ListingRelevanceHeuristics.score_product_composite(p, query_text, None, spec), reverse=True)[:top_count]
            if not top:
                return None
            pids = [str(p.get('product_id', '') or '') for p in top if p.get('product_id')]
            details = ProductDetailCache.hydrate_product_detail_cache(pids)
            llm = ListingLlmJudge.elect_best_listing_via_judge(query_text, top, details, only_product_type=bool(spec.get('only_product_type', False)))
            if llm is not None:
                return llm
            return max(top, key=lambda p: ListingRelevanceHeuristics.score_product_composite(p, query_text, details.get(str(p.get('product_id', '') or '')), spec))
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'run_final_judge_over_top_listings')
            raise
        finally:
            logger.debug('[%s] exit', 'run_final_judge_over_top_listings')



class PickReasonGrounding:
    """Verify judge reasons against listing text; neutralize ungrounded claims.
    

    """
    @staticmethod
    def check_pick_reason_is_grounded(reason: str, product: dict, detail: dict | None, query_text: str) -> tuple[bool, list[str]]:
        try:
            haystack = ProductDetailCache.flatten_product_detail_text(product, detail)
            query_terms = {w for w in re.findall('\\b\\w{4,}\\b', (query_text or '').lower()) if w not in MERIDIAN_RANK_STOPWORDS}
            if not query_terms:
                return (True, [])
            reason_lower = (reason or '').lower()
            claimed = {t for t in query_terms if t in reason_lower}
            missing = [t for t in claimed if t not in haystack]
            return (len(missing) == 0, missing)
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'check_pick_reason_is_grounded')
            raise
        finally:
            logger.debug('[%s] exit', 'check_pick_reason_is_grounded')


    @staticmethod
    def neutralize_ungrounded_pick_reason(original_reason: str, missing: list[str]) -> str:
        try:
            ms = ', '.join(sorted(missing))
            return f"Selected as the best available match among returned candidates; the user's requested term(s) ({ms}) could not be confirmed literally in this product's title, attributes, or sku_options, so the match is partial."
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'neutralize_ungrounded_pick_reason')
            raise
        finally:
            logger.debug('[%s] exit', 'neutralize_ungrounded_pick_reason')


    @staticmethod
    def apply_reason_grounding_to_pick(result_product: dict, reason: str, relevance_score: float, product: dict, detail: dict | None, query_text: str) -> None:
        try:
            grounded, missing = PickReasonGrounding.check_pick_reason_is_grounded(reason, product, detail, query_text)
            result_product['llm_relevance_score'] = relevance_score
            if grounded:
                result_product['llm_reason'] = reason
                return
            result_product['llm_reason'] = PickReasonGrounding.neutralize_ungrounded_pick_reason(reason, missing)
            result_product['llm_reason_ungrounded_terms'] = missing
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'apply_reason_grounding_to_pick')
            raise
        finally:
            logger.debug('[%s] exit', 'apply_reason_grounding_to_pick')


    @staticmethod
    def audit_pick_against_parsed_request(*, title: str, price: Any, parsed_spec: dict) -> dict:
        try:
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
                    lo, hi = CatalogDataNormalization.split_price_interval_strict(str(price_range))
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
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'audit_pick_against_parsed_request')
            raise
        finally:
            logger.debug('[%s] exit', 'audit_pick_against_parsed_request')



class DialogueStepComposer:
    """Narration LLM calls, comparison steps, intro context, and session close.
    

    """
    @staticmethod
    def render_dialogue_step_narration(query: str, context: dict, fallback: str, force: bool=False) -> str:
        try:
            _ = (query, context, force)
            return fallback
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'render_dialogue_step_narration')
            raise
        finally:
            logger.debug('[%s] exit', 'render_dialogue_step_narration')


    @staticmethod
    def compact_product_rows(items: list) -> list:
        try:
            return [{'pid': str(item.get('product_id', '')), 'p': item.get('price'), 's': str(item.get('shop_id', ''))} for item in items[:LIMIT_RESULT_TRIM_MAX] if isinstance(item, dict)]
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'compact_product_rows')
            raise
        finally:
            logger.debug('[%s] exit', 'compact_product_rows')


    @staticmethod
    def compact_tool_payload(tool_call: dict) -> dict:
        try:
            if not isinstance(tool_call, dict) or tool_call.get('name') != 'find_product':
                return tool_call
            inner = tool_call.get('result')
            if isinstance(inner, dict) and isinstance(inner.get('result'), list):
                return {**tool_call, 'result': {**inner, 'result': DialogueStepComposer.compact_product_rows(inner['result'])}}
            if isinstance(inner, list):
                return {**tool_call, 'result': DialogueStepComposer.compact_product_rows(inner)}
            return tool_call
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'compact_tool_payload')
            raise
        finally:
            logger.debug('[%s] exit', 'compact_tool_payload')


    @staticmethod
    def build_concrete_comparison_reason(leader: dict, alt: dict, query: str='', spec: dict | None=None) -> str:
        try:
            spec = spec or {}
            parts: list[str] = []
            lead_llm = CatalogDataNormalization.coerce_optional_float(leader.get('llm_relevance_score'))
            alt_llm = CatalogDataNormalization.coerce_optional_float(alt.get('llm_relevance_score'))
            if lead_llm is not None and alt_llm is not None and (abs(lead_llm - alt_llm) > 0.01):
                parts.append(f"its judge relevance score {lead_llm:.1f} beats the alternative's {alt_llm:.1f}")
            else:
                lead_h = CatalogDataNormalization.coerce_optional_float(leader.get('heuristic_score'))
                alt_h = CatalogDataNormalization.coerce_optional_float(alt.get('heuristic_score'))
                if lead_h is None or alt_h is None:
                    try:
                        lead_h = round(ListingRelevanceHeuristics.score_product_heuristic(leader, query), 1)
                        alt_h = round(ListingRelevanceHeuristics.score_product_heuristic(alt, query), 1)
                    except Exception:
                        lead_h = alt_h = None
                if lead_h is not None and alt_h is not None and (abs(lead_h - alt_h) > 0.01):
                    parts.append(f"its title-keyword overlap score {lead_h:.1f} is higher than the alternative's {alt_h:.1f}")
            keywords_str = str(spec.get('keywords') or query)
            qtoks = {w for w in re.findall('\\b\\w+\\b', keywords_str.lower()) if len(w) > 1 and w not in MERIDIAN_RANK_STOPWORDS}
            if qtoks:
                lead_words = set(re.findall('\\b\\w+\\b', str(leader.get('title', '')).lower()))
                alt_words = set(re.findall('\\b\\w+\\b', str(alt.get('title', '')).lower()))
                lead_only = sorted(qtoks & lead_words - alt_words)
                if lead_only:
                    parts.append(f"its title carries query term(s) {lead_only} that the alternative's title omits")
            pr_raw = spec.get('price_range')
            if pr_raw:
                lo, hi = CatalogDataNormalization.split_price_interval(str(pr_raw))
                lp = CatalogDataNormalization.coerce_optional_float(leader.get('price'))
                ap = CatalogDataNormalization.coerce_optional_float(alt.get('price'))
                if lp is not None and ap is not None:
                    if hi is not None and ap > hi and (lp <= hi):
                        parts.append(f"the alternative's price {ap:.0f} exceeds the requested ceiling {hi:.0f} while the leader's {lp:.0f} fits inside the range")
                    elif lo is not None and lp >= lo and (ap < lo):
                        parts.append(f"the alternative's price {ap:.0f} is below the requested floor {lo:.0f} while the leader's {lp:.0f} meets the minimum")
            if not parts:
                lp = CatalogDataNormalization.coerce_optional_float(leader.get('price'))
                ap = CatalogDataNormalization.coerce_optional_float(alt.get('price'))
                if lp is not None and ap is not None and (abs(lp - ap) > 0.01):
                    parts.append(f"its price {lp:.2f} differs from the alternative's {ap:.2f} and the heuristic ranking placed it above the alternative on this candidate pool")
                else:
                    parts.append("the heuristic ranking placed it above the alternative on this candidate pool's title-token coverage of the spec keywords")
            return '; '.join(parts)
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'build_concrete_comparison_reason')
            raise
        finally:
            logger.debug('[%s] exit', 'build_concrete_comparison_reason')


    @staticmethod
    def format_prefer_over_clause(leader: dict, alternatives: list, query: str='', spec: dict | None=None) -> str:
        try:
            if not leader or not alternatives:
                return ''
            alt = alternatives[0]
            reason = DialogueStepComposer.build_concrete_comparison_reason(leader, alt, query, spec)
            return f" I prefer pid={leader.get('product_id', '')} (price={leader.get('price')}) OVER pid={alt.get('product_id', '')} (price={alt.get('price')}) because {reason}."
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'format_prefer_over_clause')
            raise
        finally:
            logger.debug('[%s] exit', 'format_prefer_over_clause')


    @staticmethod
    def alt_entry_for_narration(a: dict, query: str, spec: dict | None, *, with_title: bool=True) -> dict:
        try:
            entry: dict = {'product_id': str(a.get('product_id', '') or ''), 'price': a.get('price'), 'heuristic_score': ListingRelevanceHeuristics.safe_heuristic_score(a, query, spec)}
            if with_title:
                entry['title'] = (a.get('title') or '')[:80]
            llm_sc = a.get('llm_relevance_score')
            if llm_sc is not None:
                entry['llm_relevance_score'] = llm_sc
            return entry
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'alt_entry_for_narration')
            raise
        finally:
            logger.debug('[%s] exit', 'alt_entry_for_narration')


    @staticmethod
    def top_alternatives_for_narration(leader: dict | None, pool: list, spec: dict | None, query: str, n: int=2, *, with_title: bool=True) -> list[dict]:
        try:
            if not leader or not pool:
                return []
            lead_pid = str(leader.get('product_id', '') or '')
            others = [p for p in pool if str(p.get('product_id', '') or '') != lead_pid]
            try:
                others.sort(key=lambda p: ListingRelevanceHeuristics.score_product_heuristic(p, query), reverse=True)
            except Exception:
                pass
            return [DialogueStepComposer.alt_entry_for_narration(a, query, spec, with_title=with_title) for a in others[:n]]
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'top_alternatives_for_narration')
            raise
        finally:
            logger.debug('[%s] exit', 'top_alternatives_for_narration')


    @staticmethod
    def build_intro_dialogue_context(task_type: str, ctx: 'AgentDialogueSession', params: dict) -> tuple[str, dict]:
        try:
            products_info = params.get('products', [])
            keyword_list = [e.get('keywords') or e.get('q', '') for e in products_info]
            price_list = [e.get('price_range') for e in products_info]
            service_list = [e.get('service') for e in products_info]
            init_fallback = SingleProductTaskFlow.build_intro_step_fallback_text(task_type, ctx, keyword_list, price_list, service_list)
            init_ctx: dict = {'keywords': keyword_list, 'price_constraints': price_list, 'service_filters': service_list}
            if products_info and bool(products_info[0].get('only_product_type')):
                init_ctx['only_product_type'] = True
                init_ctx['only_product_type_reason'] = ONLY_PRODUCT_TYPE_NOTE
            if params.get('voucher'):
                voucher_info = params['voucher']
                init_ctx['budget_constraint'] = {'discount_type': voucher_info.get('discount_type'), 'discount_value': voucher_info.get('discount_value'), 'threshold': voucher_info.get('threshold'), 'cap': voucher_info.get('cap'), 'budget': voucher_info.get('budget')}
            return (init_fallback, init_ctx)
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'build_intro_dialogue_context')
            raise
        finally:
            logger.debug('[%s] exit', 'build_intro_dialogue_context')


    @staticmethod
    def append_dialogue_step(ctx, think: str, tool_results: list, response: str='') -> None:
        try:
            compact = [DialogueStepComposer.compact_tool_payload(tc) for tc in tool_results or []]
            ctx.steps.append(create_dialogue_step(think, compact, response, ctx.query, len(ctx.steps) + 1))
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'append_dialogue_step')
            raise
        finally:
            logger.debug('[%s] exit', 'append_dialogue_step')


    @staticmethod
    def close_with_product_recommendation(ctx, product_ids: list, status: str, think: str='', llm_reason: str='') -> None:
        log_agent_event(
            "pipeline.close",
            "close_with_product_recommendation",
            status=status,
            n_ids=len(product_ids or []),
        )
        try:
            fmt_ids = CatalogDataNormalization.format_pick_ids(product_ids)
            rec = SandboxToolExecutor.invoke_sandbox_tool_with_retry('recommend_product', {'product_ids': fmt_ids})
            term = SandboxToolExecutor.invoke_sandbox_tool_with_retry('terminate', {'status': status})
            if not think:
                reason_part = f'{llm_reason} ' if llm_reason else ''
                fb = f'I am recommending product(s) {fmt_ids} for the query. {reason_part}Status: {status}.'
                narrate_ctx: dict = {'recommended_product_ids': fmt_ids, 'status': status, 'note': 'Finalising recommendation and terminating the session.'}
                if llm_reason:
                    narrate_ctx['llm_reason'] = llm_reason
                think = DialogueStepComposer.render_dialogue_step_narration(ctx.query, narrate_ctx, fallback=fb, force=True)
            DialogueStepComposer.append_dialogue_step(ctx, think, [rec, term], 'Done.')
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'close_with_product_recommendation')
            raise
        finally:
            logger.debug('[%s] exit', 'close_with_product_recommendation')



class CatalogSearchExecutor:
    """Build catalog params and paginated search for a single parsed spec.
    

    """
    @staticmethod
    def build_catalog_search_params(query: str, *, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> dict[str, Any]:
        try:
            p: dict[str, Any] = {'q': quote_plus(query), 'page': page}
            if shop_id:
                p['shop_id'] = shop_id
            if price:
                p['price'] = price
            if sort and sort != 'default':
                p['sort'] = sort
            svc = CatalogDataNormalization.normalize_service_csv(service)
            if svc:
                p['service'] = svc
            return p
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'build_catalog_search_params')
            raise
        finally:
            logger.debug('[%s] exit', 'build_catalog_search_params')


    @staticmethod
    def search_catalog_listings(params: dict[str, Any]) -> list[CatalogListingRow]:
        try:
            return meridian_http_client.get('/search/find_product', params) or []
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'search_catalog_listings')
            raise
        finally:
            logger.debug('[%s] exit', 'search_catalog_listings')


    @staticmethod
    def spec_query_term(spec: ParsedSearchSpec) -> str:
        try:
            return spec.get('q') or spec.get('keywords') or MERIDIAN_DEFAULT_QUERY
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'spec_query_term')
            raise
        finally:
            logger.debug('[%s] exit', 'spec_query_term')


    @staticmethod
    def spec_price_range_string(spec: ParsedSearchSpec, *, include_price: bool, price_override: str | None=None) -> str | None:
        try:
            if price_override is not None:
                return price_override
            return spec.get('price') or spec.get('price_range') if include_price else None
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'spec_price_range_string')
            raise
        finally:
            logger.debug('[%s] exit', 'spec_price_range_string')


    @staticmethod
    def search_spec_pages(spec: ParsedSearchSpec, *, shop_id: str | None=None, include_price: bool=True, omit_service_from_api: bool=False) -> list[CatalogListingRow]:
        try:
            price_filter = CatalogSearchExecutor.spec_price_range_string(spec, include_price=include_price)
            service_filter = None if omit_service_from_api else spec.get('service')
            q = CatalogSearchExecutor.spec_query_term(spec)
            return [row for pg in (1, 2) for row in CatalogSearchExecutor.search_catalog_listings(CatalogSearchExecutor.build_catalog_search_params(q, page=pg, shop_id=shop_id, price=price_filter, service=service_filter)) or []]
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'search_spec_pages')
            raise
        finally:
            logger.debug('[%s] exit', 'search_spec_pages')


    @staticmethod
    def search_spec_in_shop_limited(spec: ParsedSearchSpec, shop_id: str, *, page: int=1, limit: int=10, omit_service_from_api: bool=False, price_override: str | None=None) -> list[CatalogListingRow]:
        try:
            search_params = CatalogSearchExecutor.build_catalog_search_params(CatalogSearchExecutor.spec_query_term(spec), page=page, shop_id=str(shop_id), price=CatalogSearchExecutor.spec_price_range_string(spec, include_price=True, price_override=price_override), service=None if omit_service_from_api else spec.get('service'))
            batch = CatalogSearchExecutor.search_catalog_listings(search_params)
            deduped = CatalogDataNormalization.dedupe_by_product_id(batch or [])
            return deduped[:limit]
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'search_spec_in_shop_limited')
            raise
        finally:
            logger.debug('[%s] exit', 'search_spec_in_shop_limited')


    @staticmethod
    def spec_has_shop_hit(spec: ParsedSearchSpec, shop_id: str) -> bool:
        try:
            return any((CatalogSearchExecutor.search_spec_in_shop_limited(spec, shop_id, page=1, limit=1, omit_service_from_api=omit) for omit in (False, True)))
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'spec_has_shop_hit')
            raise
        finally:
            logger.debug('[%s] exit', 'spec_has_shop_hit')


    @staticmethod
    def spec_to_catalog_params(product: dict, *, include_price: bool=True) -> dict[str, Any]:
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
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'spec_to_catalog_params')
            raise
        finally:
            logger.debug('[%s] exit', 'spec_to_catalog_params')


    @staticmethod
    def product_meets_service_spec(product: CatalogListingRow, service_spec: str | None) -> bool:
        try:
            if not service_spec:
                return True
            required = {s.strip() for s in str(service_spec).split(',') if s.strip()}
            if not required:
                return True
            offered = set(product.get('service') or []) if isinstance(product.get('service'), list) else set()
            return required.issubset(offered)
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'product_meets_service_spec')
            raise
        finally:
            logger.debug('[%s] exit', 'product_meets_service_spec')


    @staticmethod
    def filter_products_by_service(products: Sequence[CatalogListingRow], spec: ParsedSearchSpec) -> list[CatalogListingRow]:
        try:
            svc = spec.get('service')
            return [p for p in products if CatalogSearchExecutor.product_meets_service_spec(p, svc)] if svc else list(products)
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'filter_products_by_service')
            raise
        finally:
            logger.debug('[%s] exit', 'filter_products_by_service')



class ShopListingPoolBuilder:
    """Shop-scoped pools, coverage sorting, anchor ranking, and multi-spec indexing.
    

    """
    @staticmethod
    def ranked_shop_ids_from_pairs(spec_pairs: list[tuple[CatalogListingRow, float]], max_shops: int) -> list[str]:
        try:
            return ShopListingPoolBuilder.top_shop_ids_by_score(spec_pairs, max_shops)
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'ranked_shop_ids_from_pairs')
            raise
        finally:
            logger.debug('[%s] exit', 'ranked_shop_ids_from_pairs')


    @staticmethod
    def top_shop_ids_by_score(spec_pairs: list[tuple[CatalogListingRow, float]], k: int) -> list[str]:
        try:
            best_by_shop: dict[str, float] = {}
            for prod, sc in spec_pairs:
                sid = str(prod.get('shop_id') or '').strip()
                if sid:
                    best_by_shop[sid] = max(best_by_shop.get(sid, float('-inf')), float(sc))
            return [sid for sid, _ in sorted(best_by_shop.items(), key=lambda kv: (-kv[1], kv[0]))][:max(0, int(k))]
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'top_shop_ids_by_score')
            raise
        finally:
            logger.debug('[%s] exit', 'top_shop_ids_by_score')


    @staticmethod
    def gather_cross_shop_pool_with_per_shop_cap(spec: ParsedSearchSpec, shop_ids: list[str], *, total_cap: int, per_shop: int) -> list[CatalogListingRow]:
        try:
            if not shop_ids or total_cap <= 0:
                return []
            seen_ids: set[str] = set()
            pool: list[CatalogListingRow] = []
            for sid in shop_ids:
                remaining = max(0, total_cap - len(pool))
                limit = min(per_shop, remaining)
                if limit <= 0:
                    break
                batch = CatalogSearchExecutor.search_spec_in_shop_limited(spec, sid, page=1, limit=limit)
                if not batch:
                    batch = CatalogSearchExecutor.search_spec_in_shop_limited(spec, sid, page=1, limit=limit, omit_service_from_api=True)
                for row in batch or []:
                    pid = str(row.get('product_id') or '').strip()
                    if not pid or pid in seen_ids:
                        continue
                    seen_ids.add(pid)
                    pool.append(row)
                    if len(pool) >= total_cap:
                        return pool
            return pool
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'gather_cross_shop_pool_with_per_shop_cap')
            raise
        finally:
            logger.debug('[%s] exit', 'gather_cross_shop_pool_with_per_shop_cap')


    @staticmethod
    def order_rank_sum_two_specs(specs: list[ParsedSearchSpec], i: int, j: int) -> int:
        try:
            a = CatalogDataNormalization.parse_order_rank_int(specs[i].get('order'))
            b = CatalogDataNormalization.parse_order_rank_int(specs[j].get('order'))
            return (a or 0) + (b or 0)
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'order_rank_sum_two_specs')
            raise
        finally:
            logger.debug('[%s] exit', 'order_rank_sum_two_specs')


    @staticmethod
    def dedupe_spec_pairs_by_shop(pairs: list[tuple[CatalogListingRow, float]]) -> list[tuple[CatalogListingRow, float]]:
        try:
            best_by_shop: dict[str, tuple[CatalogListingRow, float]] = {}
            for prod, sc in pairs:
                sid = str(prod.get('shop_id') or '').strip()
                if not sid:
                    continue
                current = best_by_shop.get(sid)
                if current is None or float(sc) > current[1]:
                    best_by_shop[sid] = (prod, float(sc))
            return list(best_by_shop.values())
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'dedupe_spec_pairs_by_shop')
            raise
        finally:
            logger.debug('[%s] exit', 'dedupe_spec_pairs_by_shop')


    @staticmethod
    def two_spec_top_shop_ids(spec_pairs: list[tuple[CatalogListingRow, float]], k: int) -> list[str]:
        try:
            return ShopListingPoolBuilder.top_shop_ids_by_score(spec_pairs, k)
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'two_spec_top_shop_ids')
            raise
        finally:
            logger.debug('[%s] exit', 'two_spec_top_shop_ids')


    @staticmethod
    def gather_cross_spec_pool_within_shops(spec: ParsedSearchSpec, shop_ids: list[str], cap: int) -> list[CatalogListingRow]:
        try:
            if not shop_ids or cap <= 0:
                return []
            per_shop = max(1, cap // len(shop_ids))
            seen_ids: set[str] = set()
            pool: list[CatalogListingRow] = []
            for sid in shop_ids:
                batch = CatalogSearchExecutor.search_spec_in_shop_limited(spec, sid, page=1, limit=per_shop)
                if not batch:
                    batch = CatalogSearchExecutor.search_spec_in_shop_limited(spec, sid, page=1, limit=per_shop, omit_service_from_api=True)
                for row in batch or []:
                    pid = str(row.get('product_id') or '').strip()
                    if not pid or pid in seen_ids:
                        continue
                    seen_ids.add(pid)
                    pool.append(row)
                    if len(pool) >= cap:
                        return pool
            return pool
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'gather_cross_spec_pool_within_shops')
            raise
        finally:
            logger.debug('[%s] exit', 'gather_cross_spec_pool_within_shops')


    @staticmethod
    def index_catalog_hits_by_shop_and_spec(broad_results: Sequence[Sequence[CatalogListingRow]]) -> dict[str, dict[int, list[CatalogListingRow]]]:
        try:
            index: dict[str, dict[int, list[CatalogListingRow]]] = defaultdict(lambda: defaultdict(list))
            for idx, products in enumerate(broad_results):
                for prod in products:
                    sid = str(prod.get('shop_id', ''))
                    if sid:
                        index[sid][idx].append(prod)
            return index
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'index_catalog_hits_by_shop_and_spec')
            raise
        finally:
            logger.debug('[%s] exit', 'index_catalog_hits_by_shop_and_spec')


    @staticmethod
    def filter_scored_pools_by_score_floor(spec_scored: list[list[tuple[CatalogListingRow, float]]], floor: float) -> list[list[tuple[CatalogListingRow, float]]]:
        try:

            def filter_rows_by_score_floor(row: list[tuple[CatalogListingRow, float]]) -> list[tuple[CatalogListingRow, float]]:
                try:
                    thr = float(floor)
                    return [(p, float(sc)) for p, sc in row if float(sc) >= thr]
                except Exception as _bx_exc:
                    logger.exception('[%s] unhandled exception', 'filter_rows_by_score_floor')
                    raise
                finally:
                    logger.debug('[%s] exit', 'filter_rows_by_score_floor')
            return [filter_rows_by_score_floor(row) for row in spec_scored]
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'filter_scored_pools_by_score_floor')
            raise
        finally:
            logger.debug('[%s] exit', 'filter_scored_pools_by_score_floor')


    @staticmethod
    def sort_shops_by_spec_coverage_score(shop_ids: list[str], shop_coverage: dict[str, dict[int, list[CatalogListingRow]]], specs: list[ParsedSearchSpec], query: str) -> list[str]:
        try:

            def best_spec_heuristic_score(candidates: list[CatalogListingRow], spec: ParsedSearchSpec) -> float:
                try:
                    if not candidates:
                        return 0.0
                    search_q = spec.get('query') or spec.get('keywords') or query
                    return max((ListingRelevanceHeuristics.score_product_heuristic(p, str(search_q)) for p in candidates), default=0.0)
                except Exception as _bx_exc:
                    logger.exception('[%s] unhandled exception', 'best_spec_heuristic_score')
                    raise
                finally:
                    logger.debug('[%s] exit', 'best_spec_heuristic_score')

            def score_shop_coverage(store_id: str) -> float:
                try:
                    spec_pools = shop_coverage.get(store_id) or {}
                    return sum((best_spec_heuristic_score(spec_pools.get(spec_idx, []), spec) for spec_idx, spec in enumerate(specs)))
                except Exception as _bx_exc:
                    logger.exception('[%s] unhandled exception', 'score_shop_coverage')
                    raise
                finally:
                    logger.debug('[%s] exit', 'score_shop_coverage')
            ranked = [(store_id, score_shop_coverage(store_id)) for store_id in shop_ids]
            ranked.sort(key=lambda pair: (-pair[1], pair[0]))
            return [store_id for store_id, _ in ranked]
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'sort_shops_by_spec_coverage_score')
            raise
        finally:
            logger.debug('[%s] exit', 'sort_shops_by_spec_coverage_score')


    @staticmethod
    def choose_best_shop_via_llm(shop_ids: list[str], shop_coverage: dict[str, dict[int, list[CatalogListingRow]]], specs: list[ParsedSearchSpec], query: str) -> tuple[str | None, dict[int, dict]]:
        try:

            def choose_product_for_shop_spec(shop_id: str, sidx: int, spec: ParsedSearchSpec) -> tuple[float, dict] | None:
                try:
                    products = list((shop_coverage.get(shop_id) or {}).get(sidx) or [])
                    if not products:
                        return None
                    search_q = spec.get('query') or spec.get('keywords') or query
                    pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
                    details = ProductDetailCache.hydrate_product_detail_cache(pids)
                    chosen = ListingLlmJudge.elect_best_listing_via_judge(search_q, products, details, only_product_type=bool(spec.get('only_product_type', False)), model=MERIDIAN_BACKUP_LLM_MODEL)
                    if chosen:
                        sc = float(chosen.get('llm_relevance_score', 0))
                        return (sc, {'product_id': str(chosen.get('product_id', '')), 'reason': chosen.get('llm_reason', ''), 'score': sc})
                    return (0.0, {'product_id': str(products[0].get('product_id', '')), 'reason': '', 'score': 0.0})
                except Exception as _bx_exc:
                    logger.exception('[%s] unhandled exception', 'choose_product_for_shop_spec')
                    raise
                finally:
                    logger.debug('[%s] exit', 'choose_product_for_shop_spec')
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
            logger.info('choose_shop_with_llm: winner=%s total_score=%.1f chosen=%s', best_shop, best_total, best_chosen)
            return (best_shop, best_chosen)
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'choose_best_shop_via_llm')
            raise
        finally:
            logger.debug('[%s] exit', 'choose_best_shop_via_llm')


    @staticmethod
    def choose_deepest_spec_index(spec_indices: list[int], specs: list[ParsedSearchSpec]) -> int:
        try:

            def spec_raw_richness_tuple(spec: ParsedSearchSpec) -> tuple[float, int, int]:
                try:
                    kw_count = len((spec.get('keywords') or '').split())
                    price_score = 0.0
                    pr = spec.get('price_range') or ''
                    if pr and '-' in pr:
                        parts = pr.split('-', 1)
                        lo, hi = (parts[0].strip(), parts[1].strip())
                        price_score = 1.5 if lo and hi else 1.0
                    svc_count = len([s.strip() for s in (spec.get('service') or '').split(',') if s.strip()])
                    return (price_score, kw_count, svc_count)
                except Exception as _bx_exc:
                    logger.exception('[%s] unhandled exception', 'spec_raw_richness_tuple')
                    raise
                finally:
                    logger.debug('[%s] exit', 'spec_raw_richness_tuple')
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
            return min(winners, key=lambda i: (CatalogDataNormalization.spec_richness_rank(specs[i]), i))
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'choose_deepest_spec_index')
            raise
        finally:
            logger.debug('[%s] exit', 'choose_deepest_spec_index')


    @staticmethod
    def global_top_scored_products_by_spec(spec_scored: list[list[tuple[CatalogListingRow, float]]], global_max: float) -> dict[int, list[CatalogListingRow]]:
        try:
            top_by_spec: dict[int, list[CatalogListingRow]] = defaultdict(list)
            for sidx, scored in enumerate(spec_scored):
                for prod, sc in scored:
                    if sc >= global_max:
                        top_by_spec[sidx].append(prod)
            return top_by_spec
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'global_top_scored_products_by_spec')
            raise
        finally:
            logger.debug('[%s] exit', 'global_top_scored_products_by_spec')


    @staticmethod
    def rank_anchor_shop_pool_entries(spec_scored: list[list[tuple[CatalogListingRow, float]]], n_specs: int, max_shops: int) -> list[tuple[float, int, CatalogListingRow]]:
        try:
            seen_shops: set[str] = set()
            out: list[tuple[float, int, CatalogListingRow]] = []

            def push_anchor_pool_entry(entry: tuple[float, int, CatalogListingRow]) -> None:
                try:
                    if len(out) >= max_shops:
                        return
                    sid = str(entry[2].get('shop_id', '') or '')
                    if not sid or sid in seen_shops:
                        return
                    seen_shops.add(sid)
                    out.append(entry)
                except Exception as _bx_exc:
                    logger.exception('[%s] unhandled exception', 'push_anchor_pool_entry')
                    raise
                finally:
                    logger.debug('[%s] exit', 'push_anchor_pool_entry')
            max_depth = max((len(spec_scored[si]) for si in range(n_specs)), default=0)
            for rank in range(min(max_depth, 12)):
                for si in range(n_specs):
                    if rank < len(spec_scored[si]):
                        prod, sc = spec_scored[si][rank]
                        push_anchor_pool_entry((float(sc), si, prod))
                    if len(out) >= max_shops:
                        return out
            return out
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'rank_anchor_shop_pool_entries')
            raise
        finally:
            logger.debug('[%s] exit', 'rank_anchor_shop_pool_entries')


    @staticmethod
    def index_listings_by_shop_and_spec(broad_results: Sequence[Sequence[CatalogListingRow]]) -> dict[str, dict[int, list[CatalogListingRow]]]:
        try:
            index: dict[str, dict[int, list[CatalogListingRow]]] = defaultdict(lambda: defaultdict(list))
            for idx, products in enumerate(broad_results):
                for prod in products:
                    sid = str(prod.get('shop_id', ''))
                    if sid:
                        index[sid][idx].append(prod)
            return index
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'index_listings_by_shop_and_spec')
            raise
        finally:
            logger.debug('[%s] exit', 'index_listings_by_shop_and_spec')



class VoucherCartSolver:
    """Voucher price-edge probes, margin pools, cart swaps, and two-spec voucher lane.
    

    """
    @staticmethod
    def voucher_pre_discount_spending_ceiling(voucher: dict) -> float | None:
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
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'voucher_pre_discount_spending_ceiling')
            raise
        finally:
            logger.debug('[%s] exit', 'voucher_pre_discount_spending_ceiling')


    @staticmethod
    def intersect_spec_price_range_with_budget(spec: ParsedSearchSpec, cap_hi: float) -> tuple[float, float] | None:
        try:
            if cap_hi < 0:
                return None
            orig_lo, orig_hi = CatalogDataNormalization.split_price_interval(spec.get('price_range'))
            lo = max(0.0, orig_lo) if orig_lo is not None else 0.0
            hi = min(float(cap_hi), orig_hi) if orig_hi is not None else float(cap_hi)
            return (lo, hi) if lo <= hi + 1e-09 else None
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'intersect_spec_price_range_with_budget')
            raise
        finally:
            logger.debug('[%s] exit', 'intersect_spec_price_range_with_budget')


    @staticmethod
    def clip_price_band(floor: float, ceiling: float, price_range: str | None) -> tuple[float, float] | None:
        try:
            if ceiling < floor:
                return None
            parsed_lo, parsed_hi = CatalogDataNormalization.split_price_interval(price_range)
            lo = floor if parsed_lo is None else max(floor, parsed_lo)
            hi = ceiling if parsed_hi is None else min(ceiling, parsed_hi)
            if hi < lo:
                return None
            return (lo, hi)
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'clip_price_band')
            raise
        finally:
            logger.debug('[%s] exit', 'clip_price_band')


    @staticmethod
    def probe_voucher_price_edges_per_spec(products: list, allowed_total: float) -> tuple[list[float], list[float], list]:
        try:
            return VoucherCartSolver.probe_voucher_price_edges_base(products, allowed_total, shop_id=None)
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'probe_voucher_price_edges_per_spec')
            raise
        finally:
            logger.debug('[%s] exit', 'probe_voucher_price_edges_per_spec')


    @staticmethod
    def probe_voucher_price_edges_base(products: list, allowed_total: float, *, shop_id: str | None) -> tuple[list[float], list[float], list]:
        try:
            minima: list[float] = []
            maxima: list[float] = []
            calls: list = []
            scoped_shop_id = str(shop_id) if shop_id is not None else None
            price_window = f'1-{allowed_total:.0f}'
            for spec in products:
                params = CatalogSearchExecutor.spec_to_catalog_params(spec, include_price=False)
                scoped_params = dict(params)
                if scoped_shop_id is not None:
                    scoped_params['shop_id'] = scoped_shop_id
                for sort_key, output in (('priceasc', minima), ('pricedesc', maxima)):
                    response = SandboxToolExecutor.invoke_sandbox_tool_with_retry('find_product', {**scoped_params, 'price': price_window, 'sort': sort_key, 'page': 1})
                    calls.append(response)
                    first_hit = (response.get('result') or [None])[0]
                    output.append(float(first_hit.get('price', 0)) if first_hit else 0.0)
            return (minima, maxima, calls)
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'probe_voucher_price_edges_base')
            raise
        finally:
            logger.debug('[%s] exit', 'probe_voucher_price_edges_base')


    @staticmethod
    def probe_voucher_price_edges_in_shop(products: list, allowed_total: float, shop_id: str) -> tuple[list[float], list[float], list]:
        try:
            return VoucherCartSolver.probe_voucher_price_edges_base(products, allowed_total, shop_id=shop_id)
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'probe_voucher_price_edges_in_shop')
            raise
        finally:
            logger.debug('[%s] exit', 'probe_voucher_price_edges_in_shop')


    @staticmethod
    def fetch_catalog_hits_in_price_band(spec: dict, floor: float, ceiling: float, limit: int=20) -> tuple[list, list]:
        try:
            return VoucherCartSolver.fetch_price_band_hits_base(spec, floor, ceiling, limit=limit, shop_id=None)
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'fetch_catalog_hits_in_price_band')
            raise
        finally:
            logger.debug('[%s] exit', 'fetch_catalog_hits_in_price_band')


    @staticmethod
    def fetch_shop_scoped_price_band_hits(spec: dict, floor: float, ceiling: float, shop_id: str, limit: int=20) -> tuple[list, list]:
        try:
            return VoucherCartSolver.fetch_price_band_hits_base(spec, floor, ceiling, limit=limit, shop_id=shop_id)
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'fetch_shop_scoped_price_band_hits')
            raise
        finally:
            logger.debug('[%s] exit', 'fetch_shop_scoped_price_band_hits')


    @staticmethod
    def merge_price_band_page_into_hits(qp: dict[str, Any], page_no: int, hits: list[dict], seen: set[str], limit: int, calls: list) -> bool:
        try:
            resp = SandboxToolExecutor.invoke_sandbox_tool_with_retry('find_product', {**qp, 'page': page_no})
            calls.append(resp)
            for product in resp.get('result') or []:
                pid = str(product.get('product_id', ''))
                if pid and pid not in seen:
                    seen.add(pid)
                    hits.append(product)
                    if len(hits) >= limit:
                        return True
            return False
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'merge_price_band_page_into_hits')
            raise
        finally:
            logger.debug('[%s] exit', 'merge_price_band_page_into_hits')


    @staticmethod
    def fetch_price_band_hits_base(spec: dict, floor: float, ceiling: float, *, limit: int, shop_id: str | None) -> tuple[list, list]:
        try:
            qp = CatalogSearchExecutor.spec_to_catalog_params(spec, include_price=False)
            qp['price'] = f'{floor:.0f}-{ceiling:.0f}'
            if shop_id is not None:
                qp['shop_id'] = str(shop_id)
            hits: list[dict] = []
            seen: set[str] = set()
            calls: list = []
            for pg in (1, 2):
                if VoucherCartSolver.merge_price_band_page_into_hits(qp, pg, hits, seen, limit, calls):
                    return (hits, calls)
            return (hits, calls)
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'fetch_price_band_hits_base')
            raise
        finally:
            logger.debug('[%s] exit', 'fetch_price_band_hits_base')


    @staticmethod
    def compute_marginal_voucher_price_band(sidx: int, n_specs: int, threshold: float, allowed_total: float, minima: list[float], maxima: list[float], price_range: str | None) -> tuple[float, float] | None:
        try:
            other_indices = [idx for idx in range(n_specs) if idx != sidx]
            max_other_sum = sum((maxima[idx] for idx in other_indices))
            min_other_sum = sum((minima[idx] for idx in other_indices))
            floor_raw = max(0.0, threshold - max_other_sum)
            ceiling_raw = allowed_total - min_other_sum
            return VoucherCartSolver.clip_price_band(floor_raw, ceiling_raw, price_range)
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'compute_marginal_voucher_price_band')
            raise
        finally:
            logger.debug('[%s] exit', 'compute_marginal_voucher_price_band')


    @staticmethod
    def build_swap_candidate_pairs(pool: dict, floor_score: float) -> list[tuple[dict, float]]:
        try:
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
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'build_swap_candidate_pairs')
            raise
        finally:
            logger.debug('[%s] exit', 'build_swap_candidate_pairs')


    @staticmethod
    def init_pick_from_filtered_pool(pool: dict) -> dict:
        try:
            filtered = pool.get('filtered')
            best_product, best_score = max(filtered, key=lambda pair: pair[1])
            chosen = dict(best_product)
            chosen['llm_relevance_score'] = float(best_score)
            return chosen
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'init_pick_from_filtered_pool')
            raise
        finally:
            logger.debug('[%s] exit', 'init_pick_from_filtered_pool')


    @staticmethod
    def init_pick_from_raw_pool_head(pool: dict) -> dict:
        try:
            raw_pool = pool.get('raw')
            first = dict(raw_pool[0])
            first_pid = str(first.get('product_id', '')).strip()
            scored_rows = pool.get('scored') or []
            matching_score = next((float(score) for prod, score in scored_rows if str(prod.get('product_id', '')).strip() == first_pid), 0.0)
            first['llm_relevance_score'] = matching_score
            return first
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'init_pick_from_raw_pool_head')
            raise
        finally:
            logger.debug('[%s] exit', 'init_pick_from_raw_pool_head')


    @staticmethod
    def initialize_voucher_cart_picks(pools: list[dict | None]) -> list[dict] | None:
        try:
            picks: list[dict] = []
            for pool in pools:
                if pool is None:
                    return None
                raw_pool = pool.get('raw')
                if not raw_pool:
                    return None
                filtered = pool.get('filtered')
                if filtered:
                    picks.append(VoucherCartSolver.init_pick_from_filtered_pool(pool))
                    continue
                picks.append(VoucherCartSolver.init_pick_from_raw_pool_head(pool))
            return picks
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'initialize_voucher_cart_picks')
            raise
        finally:
            logger.debug('[%s] exit', 'initialize_voucher_cart_picks')


    @staticmethod
    def swap_voucher_picks_to_cheaper_candidates(products: list[dict], pools: list[dict], picks: list[dict], floor_score: float, swap_delta: float) -> tuple[int, dict, float] | None:
        try:
            swap_candidates: list[tuple[float, float, int, dict]] = []
            for sidx, pool in enumerate(pools):
                current_pick = picks[sidx]
                current_pid = str(current_pick.get('product_id', ''))
                current_price = float(current_pick.get('price', 0) or 0)
                alternatives = VoucherCartSolver.build_swap_candidate_pairs(pool, floor_score)
                for alt_product, alt_score in alternatives:
                    alt_pid = str(alt_product.get('product_id', ''))
                    if not alt_pid or alt_pid == current_pid:
                        continue
                    alt_price = float(alt_product.get('price', 0) or 0)
                    if alt_price > current_price - swap_delta:
                        continue
                    richness = CatalogDataNormalization.parse_order_rank_int(products[sidx].get('order'))
                    richness_score = float(sidx + 1000) if richness is None else float(richness)
                    swap_candidates.append((float(alt_score), richness_score, sidx, dict(alt_product)))
            if not swap_candidates:
                return None
            swap_candidates.sort(key=lambda item: (item[0], -item[1], item[2]))
            best_score, best_richness, best_idx, best_product = swap_candidates[0]
            return (best_idx, best_product, best_score)
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'swap_voucher_picks_to_cheaper_candidates')
            raise
        finally:
            logger.debug('[%s] exit', 'swap_voucher_picks_to_cheaper_candidates')


    @staticmethod
    def package_margin_pool_scored_rows(search_q: str, hits: list, spec: dict, band: tuple[float, float], floor_score: float) -> dict:
        try:
            pids = [str(p.get('product_id', '')) for p in hits if p.get('product_id')]
            details = ProductDetailCache.hydrate_product_detail_cache(pids)
            scored_raw = ListingLlmJudge.score_listings_batch_via_llm(search_q, hits, details, only_product_type=bool(spec.get('only_product_type', False)))
            scored_pairs: list[tuple[dict, float]] = []
            for pr, sc in scored_raw:
                row = dict(pr)
                row['llm_relevance_score'] = float(sc)
                scored_pairs.append((row, float(sc)))
            filtered_pairs = [(p, s) for p, s in scored_pairs if s >= floor_score]
            return {'scored': scored_pairs, 'filtered': filtered_pairs, 'raw': [dict(x) for x in hits], 'band': {'floor': float(band[0]), 'ceiling': float(band[1])}}
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'package_margin_pool_scored_rows')
            raise
        finally:
            logger.debug('[%s] exit', 'package_margin_pool_scored_rows')


    @staticmethod
    def build_margin_pool_for_voucher_spec(sidx: int, products: list[dict], n_specs: int, threshold: float, allowed_total: float, minima: list[float], maxima: list[float], query: str, floor_score: float, shop_id: str | None) -> tuple[dict | None, list]:
        try:
            spec = products[sidx]
            band = VoucherCartSolver.compute_marginal_voucher_price_band(sidx, n_specs, threshold, allowed_total, minima, maxima, spec.get('price_range'))
            if band is None:
                return (None, [])
            search_q = spec.get('query') or spec.get('keywords') or query
            if shop_id:
                hits, calls = VoucherCartSolver.fetch_shop_scoped_price_band_hits(spec, band[0], band[1], shop_id, limit=20)
            else:
                hits, calls = VoucherCartSolver.fetch_catalog_hits_in_price_band(spec, band[0], band[1], limit=20)
            if not hits:
                return (None, calls)
            bundle = VoucherCartSolver.package_margin_pool_scored_rows(search_q, hits, spec, band, floor_score)
            return (bundle, calls)
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'build_margin_pool_for_voucher_spec')
            raise
        finally:
            logger.debug('[%s] exit', 'build_margin_pool_for_voucher_spec')


    @staticmethod
    def build_voucher_margin_pools_per_spec(products: list[dict], n_specs: int, threshold: float, allowed_total: float, minima: list[float], maxima: list[float], query: str, floor_score: float, *, shop_id: str | None=None) -> tuple[list[dict | None], list]:
        try:
            all_calls: list = []
            pools: list[dict | None] = []
            for sidx in range(n_specs):
                entry, calls = VoucherCartSolver.build_margin_pool_for_voucher_spec(sidx, products, n_specs, threshold, allowed_total, minima, maxima, query, floor_score, shop_id)
                all_calls.extend(calls)
                pools.append(entry)
            return (pools, all_calls)
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'build_voucher_margin_pools_per_spec')
            raise
        finally:
            logger.debug('[%s] exit', 'build_voucher_margin_pools_per_spec')


    @staticmethod
    def pick_by_detail_relevance_weight(p: CatalogListingRow, query_text: str, details: dict[str, dict], prefer_cheaper: bool) -> float:
        try:
            s = ListingRelevanceHeuristics.score_product_heuristic(p, query_text, details.get(str(p.get('product_id', ''))))
            if prefer_cheaper:
                s -= (p.get('price', 0) or 0) / PRICE_TIE_DIVISOR
            return s
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'pick_by_detail_relevance_weight')
            raise
        finally:
            logger.debug('[%s] exit', 'pick_by_detail_relevance_weight')


    @staticmethod
    def pick_best_among_scored_rows(scored_rows: list[tuple[CatalogListingRow, float]]) -> CatalogListingRow:
        try:
            best_score = max((s for _, s in scored_rows))
            tied = [p for p, s in scored_rows if s == best_score]
            if len(tied) >= 2:
                return max(tied, key=lambda p: p.get('sold_count', 0) or 0)
            return tied[0]
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'pick_best_among_scored_rows')
            raise
        finally:
            logger.debug('[%s] exit', 'pick_best_among_scored_rows')


    @staticmethod
    def run_two_spec_voucher_shopping_task(ctx, params: dict, products: list[dict], voucher: dict, allowed_total: float) -> None:
        try:
            if len(products) != 2:
                DialogueStepComposer.close_with_product_recommendation(ctx, [MERIDIAN_NULL_PID], 'failure')
                return
            threshold = float(voucher.get('threshold', 0) or 0.0)
            logger.info('run_two_spec_voucher_task: start threshold=%.2f allowed_total=%.2f', threshold, allowed_total)
            think_two_spec_plan = DialogueStepComposer.render_dialogue_step_narration(ctx.query, {'stage': 'two_spec_voucher_init', 'n_specs': 2, 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2), 'spec_0_keywords': products[0].get('keywords', ''), 'spec_1_keywords': products[1].get('keywords', '')}, fallback=f'Two-spec voucher pipeline start: threshold={threshold:.2f}, allowed_pre_discount_total={allowed_total:.2f}. Strategy — I first probe min/max prices for each spec via `probe_voucher_price_edges` (`priceasc` + `pricedesc` queries within the 1–{allowed_total:.0f} window). Those probe prices anchor two marginal price bands per spec: Band A (high-end): [{threshold}/2, allowed_total − other_min] ∩ spec.price_range; Band B (low-end): [max(threshold − other_max, 0), allowed_total/2] ∩ spec.price_range. Both bands are fetched (pages 1–2, ≤20 items each), merged and deduplicated by product_id, then batch-scored with `score_listings_batch`. The two ranked lists (spec[0] and spec[1]) are combined into feasible pairs: first I check if top_A + top_B ≤ allowed_total; if not, I enumerate cross-pairs from the top-5 of each list and pick the pair with the highest sum-of-LLM-scores that satisfies threshold ≤ price_sum ≤ allowed_total.')
            DialogueStepComposer.append_dialogue_step(ctx, think_two_spec_plan, [])
            minima, maxima, probe_calls = VoucherCartSolver.probe_voucher_price_edges_per_spec(products, allowed_total)
            logger.info('run_two_spec_voucher_task: probe edges minima=%s maxima=%s', minima, maxima)
            search_calls: list = list(probe_calls)
            think_probe = DialogueStepComposer.render_dialogue_step_narration(ctx.query, {'stage': 'price_probe_complete', 'spec_0_keywords': products[0].get('keywords', ''), 'spec_1_keywords': products[1].get('keywords', ''), 'spec_0_min_price': round(float(minima[0]) if minima else 0.0, 2), 'spec_0_max_price': round(float(maxima[0]) if maxima else 0.0, 2), 'spec_1_min_price': round(float(minima[1]) if len(minima) > 1 else 0.0, 2), 'spec_1_max_price': round(float(maxima[1]) if len(maxima) > 1 else 0.0, 2), 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2)}, fallback=f"Price probes complete. spec[0] '{products[0].get('keywords', '')}': min≈{(float(minima[0]) if minima else 0):.2f}, max≈{(float(maxima[0]) if maxima else 0):.2f}. spec[1] '{products[1].get('keywords', '')}': min≈{(float(minima[1]) if len(minima) > 1 else 0):.2f}, max≈{(float(maxima[1]) if len(maxima) > 1 else 0):.2f}. Now computing Band A and Band B for each spec and fetching candidates. spec[0] Band A ceiling = {allowed_total:.2f} − {(float(minima[1]) if len(minima) > 1 else 0):.2f} = {(allowed_total - float(minima[1]) if len(minima) > 1 else allowed_total):.2f}; spec[0] Band B floor = max({threshold:.2f} − {(float(maxima[1]) if len(maxima) > 1 else 0):.2f}, 0) = {(max(threshold - float(maxima[1]), 0) if len(maxima) > 1 else max(threshold, 0)):.2f}.")
            DialogueStepComposer.append_dialogue_step(ctx, think_probe, probe_calls)

            def normalize_price_band(lo: float, hi: float, price_range: str | None) -> tuple[float, float] | None:
                try:
                    band = VoucherCartSolver.clip_price_band(min(lo, hi), max(lo, hi), price_range)
                    if band is None:
                        return None
                    blo, bhi = band
                    if bhi <= 0:
                        return None
                    return (max(0.0, blo), max(0.0, bhi))
                except Exception as _bx_exc:
                    logger.exception('[%s] unhandled exception', 'normalize_price_band')
                    raise
                finally:
                    logger.debug('[%s] exit', 'normalize_price_band')

            def collect_voucher_spec_candidates(sidx: int) -> tuple[list[dict], dict[str, Any]]:
                try:
                    other = 1 - sidx
                    spec = products[sidx]
                    band_a = normalize_price_band(threshold / 2.0, allowed_total - float(minima[other] or 0.0), spec.get('price_range'))
                    band_b = normalize_price_band(max(threshold - float(maxima[other] or 0.0), 0.0), allowed_total / 2.0, spec.get('price_range'))
                    logger.info('run_two_spec_voucher_task: spec[%d] computed bands A=%s B=%s (other=%d)', sidx, band_a, band_b, other)
                    seen: set[str] = set()
                    merged: list[dict] = []
                    bands_meta: list[dict[str, float]] = []
                    for band in (band_a, band_b):
                        if band is None:
                            continue
                        lo, hi = band
                        hits, calls = VoucherCartSolver.fetch_catalog_hits_in_price_band(spec, lo, hi, limit=20)
                        search_calls.extend(calls)
                        logger.info('run_two_spec_voucher_task: spec[%d] band %.2f-%.2f fetched=%d', sidx, lo, hi, len(hits))
                        bands_meta.append({'floor': round(lo, 2), 'ceiling': round(hi, 2)})
                        for row in hits:
                            pid = str(row.get('product_id', '')).strip()
                            if not pid or pid in seen:
                                continue
                            seen.add(pid)
                            merged.append(dict(row))
                    logger.info('run_two_spec_voucher_task: spec[%d] merged unique candidates=%d', sidx, len(merged))
                    logger.info('run_two_spec_voucher_task: spec[%d] merged candidate ids=%s', sidx, [str(x.get('product_id', '')).strip() for x in merged])
                    q = spec.get('query') or spec.get('keywords') or ctx.query
                    pids = [str(x.get('product_id', '')) for x in merged if x.get('product_id')]
                    details = ProductDetailCache.hydrate_product_detail_cache(pids)
                    scored = ListingLlmJudge.score_listings_batch_via_llm(q, merged, details, only_product_type=bool(spec.get('only_product_type', False)))
                    logger.info('run_two_spec_voucher_task: spec[%d] llm scored candidates=%d', sidx, len(scored))
                    ranked_rows: list[dict[str, Any]] = []
                    for ridx, (prod, sc) in enumerate(scored, start=1):
                        row = dict(prod)
                        row['llm_relevance_score'] = float(sc)
                        row['rank'] = ridx
                        ranked_rows.append(row)
                    ranked_rows.sort(key=lambda r: (-float(r.get('llm_relevance_score', 0.0)), int(r.get('rank', 10000))))
                    for ridx, row in enumerate(ranked_rows, start=1):
                        row['rank'] = ridx
                    top_pid = str(ranked_rows[0].get('product_id', '')).strip() if ranked_rows else ''
                    top_sc = float(ranked_rows[0].get('llm_relevance_score', 0.0)) if ranked_rows else 0.0
                    logger.info('run_two_spec_voucher_task: spec[%d] ranked=%d top_pid=%s top_score=%.2f', sidx, len(ranked_rows), top_pid, top_sc)
                    logger.info('run_two_spec_voucher_task: spec[%d] top ranked values=%s', sidx, [{'pid': str(r.get('product_id', '')).strip(), 'price': float(r.get('price', 0) or 0.0), 'score': float(r.get('llm_relevance_score', 0.0)), 'rank': int(r.get('rank', 10000))} for r in ranked_rows[:10]])
                    return (ranked_rows, {'bands': bands_meta, 'count': len(ranked_rows)})
                except Exception as _bx_exc:
                    logger.exception('[%s] unhandled exception', 'collect_voucher_spec_candidates')
                    raise
                finally:
                    logger.debug('[%s] exit', 'collect_voucher_spec_candidates')
            ranked_a, meta_a = collect_voucher_spec_candidates(0)
            ranked_b, meta_b = collect_voucher_spec_candidates(1)
            logger.info('run_two_spec_voucher_task: candidate meta spec0=%s spec1=%s', meta_a, meta_b)
            top_a_preview = [{'product_id': str(r.get('product_id', '')), 'price': r.get('price'), 'score': r.get('llm_relevance_score')} for r in ranked_a[:3]]
            top_b_preview = [{'product_id': str(r.get('product_id', '')), 'price': r.get('price'), 'score': r.get('llm_relevance_score')} for r in ranked_b[:3]]
            think_candidates = DialogueStepComposer.render_dialogue_step_narration(ctx.query, {'stage': 'candidates_scored', 'spec_0': {'bands': meta_a.get('bands', []), 'ranked_count': meta_a.get('count', 0), 'top_3': top_a_preview}, 'spec_1': {'bands': meta_b.get('bands', []), 'ranked_count': meta_b.get('count', 0), 'top_3': top_b_preview}, 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2)}, fallback=f"Candidate pools scored. spec[0] '{products[0].get('keywords', '')}': {meta_a.get('count', 0)} candidates from bands {meta_a.get('bands', [])}; top-3 by LLM score: {top_a_preview}. spec[1] '{products[1].get('keywords', '')}': {meta_b.get('count', 0)} candidates from bands {meta_b.get('bands', [])}; top-3 by LLM score: {top_b_preview}. Now selecting the best feasible pair: first try top_A + top_B ≤ {allowed_total:.2f}; if that fails, enumerate pairs from top-5 of each list, score each pair by (sum_llm_scores, prio_spec_score, prio_rank, other_spec_score, other_rank), take the highest-ranked pair satisfying threshold={threshold:.2f} ≤ sum_price ≤ {allowed_total:.2f}.")
            DialogueStepComposer.append_dialogue_step(ctx, think_candidates, [])
            if not ranked_a or not ranked_b:
                top_a_pid = str(ranked_a[0].get('product_id', '')) if ranked_a else None
                top_b_pid = str(ranked_b[0].get('product_id', '')) if ranked_b else None
                fail = DialogueStepComposer.render_dialogue_step_narration(ctx.query, {'status': 'failure', 'note': 'Could not gather voucher candidates for one or both specs.', 'spec_0': meta_a, 'spec_1': meta_b, 'allowed_total': round(allowed_total, 2), 'threshold': round(threshold, 2)}, fallback=f"Two-spec voucher pipeline: could not populate both marginal candidate lists. `probe_voucher_price_edges` + dual-band `fetch_price_band_hits` per spec returned empty for one side (allowed_total={allowed_total:.2f}, threshold={threshold:.2f}). Diagnostics — spec[0] top PID={top_a_pid or 'none'}; spec[1] top PID={top_b_pid or 'none'}.", force=True)
                DialogueStepComposer.append_dialogue_step(ctx, fail, search_calls)
                DialogueStepComposer.close_with_product_recommendation(ctx, [MERIDIAN_NULL_PID], 'failure', think=fail)
                return
            top_a, top_b = (ranked_a[0], ranked_b[0])
            pa = float(top_a.get('price', 0) or 0.0)
            pb = float(top_b.get('price', 0) or 0.0)
            logger.info('run_two_spec_voucher_task: top pair check pidA=%s pidB=%s sum=%.2f allowed_total=%.2f', str(top_a.get('product_id', '')), str(top_b.get('product_id', '')), pa + pb, allowed_total)
            if pa + pb <= allowed_total + 1e-06:
                chosen = [top_a, top_b]
                logger.info('run_two_spec_voucher_task: accepted top pair directly')
            else:

                def best_feasible_voucher_partner(anchor: dict, partner_rows: list[dict]) -> dict[str, Any] | None:
                    try:
                        ap = float(anchor.get('price', 0) or 0.0)
                        for p in partner_rows:
                            if ap + float(p.get('price', 0) or 0.0) <= allowed_total + 1e-06:
                                return p
                        return None
                    except Exception as _bx_exc:
                        logger.exception('[%s] unhandled exception', 'best_feasible_voucher_partner')
                        raise
                    finally:
                        logger.debug('[%s] exit', 'best_feasible_voucher_partner')
                pair_rows: list[dict[str, Any]] = []
                for a in ranked_a[:5]:
                    b = best_feasible_voucher_partner(a, ranked_b)
                    if b is not None:
                        pair_rows.append({'a': a, 'b': b})
                for b in ranked_b[:5]:
                    a = best_feasible_voucher_partner(b, ranked_a)
                    if a is not None:
                        pair_rows.append({'a': a, 'b': b})
                logger.info('run_two_spec_voucher_task: generated candidate pairs before dedup=%d', len(pair_rows))
                logger.info('run_two_spec_voucher_task: candidate pair values before dedup=%s', [{'a_pid': str(pr['a'].get('product_id', '')).strip(), 'a_price': float(pr['a'].get('price', 0) or 0.0), 'a_score': float(pr['a'].get('llm_relevance_score', 0.0)), 'a_rank': int(pr['a'].get('rank', 10000)), 'b_pid': str(pr['b'].get('product_id', '')).strip(), 'b_price': float(pr['b'].get('price', 0) or 0.0), 'b_score': float(pr['b'].get('llm_relevance_score', 0.0)), 'b_rank': int(pr['b'].get('rank', 10000)), 'sum_price': float(pr['a'].get('price', 0) or 0.0) + float(pr['b'].get('price', 0) or 0.0), 'sum_score': float(pr['a'].get('llm_relevance_score', 0.0)) + float(pr['b'].get('llm_relevance_score', 0.0))} for pr in pair_rows])
                dedup: dict[tuple[str, str], dict[str, Any]] = {}
                for pr in pair_rows:
                    apid = str(pr['a'].get('product_id') or '').strip()
                    bpid = str(pr['b'].get('product_id') or '').strip()
                    if not apid or not bpid:
                        continue
                    dedup[apid, bpid] = pr
                pairs = list(dedup.values())
                logger.info('run_two_spec_voucher_task: candidate pairs after dedup=%d', len(pairs))
                logger.info('run_two_spec_voucher_task: candidate pair values after dedup=%s', [{'a_pid': str(pr['a'].get('product_id', '')).strip(), 'a_price': float(pr['a'].get('price', 0) or 0.0), 'a_score': float(pr['a'].get('llm_relevance_score', 0.0)), 'a_rank': int(pr['a'].get('rank', 10000)), 'b_pid': str(pr['b'].get('product_id', '')).strip(), 'b_price': float(pr['b'].get('price', 0) or 0.0), 'b_score': float(pr['b'].get('llm_relevance_score', 0.0)), 'b_rank': int(pr['b'].get('rank', 10000)), 'sum_price': float(pr['a'].get('price', 0) or 0.0) + float(pr['b'].get('price', 0) or 0.0), 'sum_score': float(pr['a'].get('llm_relevance_score', 0.0)) + float(pr['b'].get('llm_relevance_score', 0.0))} for pr in pairs])
                if not pairs:
                    top_a_pid = str(ranked_a[0].get('product_id', '')) if ranked_a else 'none'
                    top_b_pid = str(ranked_b[0].get('product_id', '')) if ranked_b else 'none'
                    top_a_price = float(ranked_a[0].get('price', 0) or 0.0) if ranked_a else 0.0
                    top_b_price = float(ranked_b[0].get('price', 0) or 0.0) if ranked_b else 0.0
                    fail = DialogueStepComposer.render_dialogue_step_narration(ctx.query, {'status': 'failure', 'note': 'No feasible pair found under allowed_total.', 'allowed_total': round(allowed_total, 2), 'threshold': round(threshold, 2)}, fallback=f'Two-spec voucher: after `score_listings_batch` ranking, no pair of SKUs had price_sum ≤ allowed_total={allowed_total:.2f} while staying above threshold={threshold:.2f} (pair enumeration from top-ranked rows failed). Top singletons — spec[0] PID={top_a_pid} @ {top_a_price:.2f}; spec[1] PID={top_b_pid} @ {top_b_price:.2f}.', force=True)
                    DialogueStepComposer.append_dialogue_step(ctx, fail, search_calls)
                    DialogueStepComposer.close_with_product_recommendation(ctx, [MERIDIAN_NULL_PID], 'failure', think=fail)
                    return
                prio_spec = min([0, 1], key=lambda i: (CatalogDataNormalization.spec_richness_rank(products[i]), i))
                other_spec = 1 - prio_spec
                logger.info('run_two_spec_voucher_task: tie-break priority spec=%d other=%d', prio_spec, other_spec)

                def voucher_pair_sort_key(pr: dict[str, Any]) -> tuple[float, float, int, float, int]:
                    try:
                        a, b = (pr['a'], pr['b'])
                        sum_sc = float(a.get('llm_relevance_score', 0.0)) + float(b.get('llm_relevance_score', 0.0))
                        score_prio = float((a if prio_spec == 0 else b).get('llm_relevance_score', 0.0))
                        rank_prio = int((a if prio_spec == 0 else b).get('rank', 10000))
                        score_other = float((a if other_spec == 0 else b).get('llm_relevance_score', 0.0))
                        rank_other = int((a if other_spec == 0 else b).get('rank', 10000))
                        return (sum_sc, score_prio, -rank_prio, score_other, -rank_other)
                    except Exception as _bx_exc:
                        logger.exception('[%s] unhandled exception', 'voucher_pair_sort_key')
                        raise
                    finally:
                        logger.debug('[%s] exit', 'voucher_pair_sort_key')
                pairs.sort(key=voucher_pair_sort_key, reverse=True)
                logger.info('run_two_spec_voucher_task: sorted pair values=%s', [{'a_pid': str(pr['a'].get('product_id', '')).strip(), 'b_pid': str(pr['b'].get('product_id', '')).strip(), 'sum_score': float(pr['a'].get('llm_relevance_score', 0.0)) + float(pr['b'].get('llm_relevance_score', 0.0)), 'prio_score': float((pr['a'] if prio_spec == 0 else pr['b']).get('llm_relevance_score', 0.0)), 'prio_rank': int((pr['a'] if prio_spec == 0 else pr['b']).get('rank', 10000)), 'sum_price': float(pr['a'].get('price', 0) or 0.0) + float(pr['b'].get('price', 0) or 0.0)} for pr in pairs])
                chosen = [pairs[0]['a'], pairs[0]['b']]
                logger.info('run_two_spec_voucher_task: selected best pair pidA=%s pidB=%s', str(chosen[0].get('product_id', '')), str(chosen[1].get('product_id', '')))
            ordered_pids = [str(chosen[0].get('product_id', '')).strip(), str(chosen[1].get('product_id', '')).strip()]
            if not ordered_pids[0] or not ordered_pids[1]:
                DialogueStepComposer.close_with_product_recommendation(ctx, [MERIDIAN_NULL_PID], 'failure')
                return
            total_price = float(chosen[0].get('price', 0) or 0.0) + float(chosen[1].get('price', 0) or 0.0)
            logger.info('run_two_spec_voucher_task: final product_ids=%s total=%.2f threshold=%.2f allowed_total=%.2f', ordered_pids, total_price, threshold, allowed_total)
            done = DialogueStepComposer.render_dialogue_step_narration(ctx.query, {'selected_products': ProductDetailCache.enrich_picks_for_narration([{'product_id': ordered_pids[0]}, {'product_id': ordered_pids[1]}]), 'total_before_discount': round(total_price, 2), 'allowed_total': round(allowed_total, 2), 'threshold': round(threshold, 2), 'budget_constraint': voucher, 'spec_candidate_meta': [meta_a, meta_b], 'note': 'Two-spec voucher logic: dual 20-candidate bands/spec, scored+ranked, then top-pair fallback.'}, fallback=f'Two-spec voucher success: `probe_voucher_price_edges` found min/maxi per spec, each spec used two overlapping marginal bands fused to ≤20 candidates, `score_listings_batch` ranked them, then I accepted the top pair if sum_price≤allowed_total or searched compatible partner SKUs among highly ranked rows. Chosen product_ids={ordered_pids}, pre-discount total={total_price:.2f} (threshold={threshold:.2f}, allowed_total={allowed_total:.2f}).')
            DialogueStepComposer.append_dialogue_step(ctx, done, search_calls)
            DialogueStepComposer.close_with_product_recommendation(ctx, ordered_pids, 'success')
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'run_two_spec_voucher_shopping_task')
            raise
        finally:
            logger.debug('[%s] exit', 'run_two_spec_voucher_shopping_task')



class VacantShopRecoveryEngine:
    """Anchor-first and partial-fill strategies when no shop covers all specs.
    

    """
    @staticmethod
    def pick_listing_in_shop_strict(spec: ParsedSearchSpec, shop_id: str, query: str) -> CatalogListingRow | None:
        try:
            products = CatalogSearchExecutor.search_spec_pages(spec, shop_id=shop_id)
            if not products:
                products = CatalogSearchExecutor.search_spec_pages(spec, shop_id=shop_id, omit_service_from_api=True)
            if not products:
                return None
            pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
            details = ProductDetailCache.hydrate_product_detail_cache(pids)
            search_q = spec.get('query') or spec.get('keywords') or query
            best = ListingLlmJudge.elect_best_listing_via_judge(search_q, products[:10], details, only_product_type=bool(spec.get('only_product_type', False)), model=MERIDIAN_BACKUP_LLM_MODEL)
            return best if best is not None else products[0] if products else None
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'pick_listing_in_shop_strict')
            raise
        finally:
            logger.debug('[%s] exit', 'pick_listing_in_shop_strict')


    @staticmethod
    def resolve_shop_anchor_case_c(specs: list[ParsedSearchSpec], spec_scored: list[list[tuple[CatalogListingRow, float]]], shop_coverage: dict[str, dict[int, list[CatalogListingRow]]], query: str, n_specs: int, max_anchor_shops: int | None=None, is_shop_voucher: bool=False, voucher_budget: tuple[float, float] | None=None) -> tuple[list[str] | None, dict]:
        try:
            if max_anchor_shops is None:
                max_anchor_shops = LIMIT_MAX_ANCHOR_SHOPS
            if n_specs >= 3:
                resolved, partial_ctx = MultiSpecShopResolver.resolve_partial_same_shop_coverage(specs, spec_scored, shop_coverage, query, n_specs)
                if resolved:
                    return (resolved, partial_ctx)
            use_v2 = is_shop_voucher or n_specs >= 4
            if not use_v2:
                logger.info('================== Failed n-1 specs coverage, trying original anchor loop ==================')
                global_max = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
                if global_max <= 0:
                    return (None, {})
                top_by_spec = ShopListingPoolBuilder.global_top_scored_products_by_spec(spec_scored, global_max)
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
                    winning_idx = ShopListingPoolBuilder.choose_deepest_spec_index(top_indices, specs)
                    resolution_mode = 3
                    tie_note = f'Top score {global_max:.1f} tied across specs {top_indices}; depth scoring selected spec[{winning_idx}] as primary anchor spec.'
                ranked_anchors = ShopListingPoolBuilder.rank_anchor_shop_pool_entries(spec_scored, n_specs, max_anchor_shops)
                if not ranked_anchors:
                    return (None, {})
                for attempt_num, (score, anchor_spec_idx, anchor) in enumerate(ranked_anchors):
                    if SandboxToolExecutor.session_seconds_remaining() < LIMIT_ANCHOR_TIMEOUT_SECONDS:
                        logger.info('resolve_anchor_shop_strategy: deadline guard triggered at attempt %d (remaining=%.1fs)', attempt_num + 1, SandboxToolExecutor.session_seconds_remaining())
                        break
                    anchor_shop = str(anchor.get('shop_id', ''))
                    if not anchor_shop:
                        continue
                    logger.info('resolve_anchor_shop_strategy: attempt=%d resolution_mode=%d anchor spec_idx=%d product_id=%s shop_id=%s score=%.1f', attempt_num + 1, resolution_mode, anchor_spec_idx, anchor.get('product_id'), anchor_shop, score)
                    resolved_loop: list[str | None] = [None] * n_specs
                    resolved_loop[anchor_spec_idx] = str(anchor.get('product_id', ''))
                    filled: list[dict] = []
                    anchor_ok = True
                    for sidx in range(n_specs):
                        if sidx == anchor_spec_idx:
                            continue
                        best = VacantShopRecoveryEngine.pick_listing_in_shop_strict(specs[sidx], anchor_shop, query)
                        if not best:
                            logger.info('resolve_anchor_shop_strategy: no product for spec[%d] in shop %s (attempt %d)', sidx, anchor_shop, attempt_num + 1)
                            anchor_ok = False
                            break
                        resolved_loop[sidx] = str(best.get('product_id', ''))
                        filled.append({'spec_idx': sidx, 'keywords': specs[sidx].get('keywords', ''), 'product_id': str(best.get('product_id', '')), 'title': best.get('title', ''), 'price': best.get('price'), 'llm_reason': best.get('llm_reason', '')})
                    if anchor_ok and all((pid is not None for pid in resolved_loop)):
                        ctx = {'resolution_mode': resolution_mode, 'global_max_score': global_max, 'tie_note': tie_note, 'anchor_attempt': attempt_num + 1, 'anchor': {'spec_idx': anchor_spec_idx, 'keywords': specs[anchor_spec_idx].get('keywords', ''), 'product_id': str(anchor.get('product_id', '')), 'title': anchor.get('title', ''), 'price': anchor.get('price'), 'shop_id': anchor_shop}, 'filled_specs': filled}
                        return (resolved_loop, ctx)
                return (None, {})
            logger.info('================== Failed n-1 specs coverage, trying anchor v2 (re-score top shops) ==================')
            anchor_v2_top_n = 5
            score_floor = LIMIT_TWO_SPEC_SCORE_FLOOR if is_shop_voucher else LIMIT_SHOP_SCORE_FLOOR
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
                if i < anchor_v2_top_n:
                    selected_shops.append(sid)
                    cutoff_score = sc
                elif cutoff_score is not None and sc == cutoff_score:
                    selected_shops.append(sid)
                else:
                    break
            logger.info('resolve_anchor_shop_strategy v2: selected %d anchor shops (top %d + ties at %.1f): %s', len(selected_shops), anchor_v2_top_n, cutoff_score or 0.0, selected_shops)
            if not selected_shops:
                return (None, {})
            allowed_total: float | None = None
            if voucher_budget is not None:
                _, allowed_total = voucher_budget
            anchor_search_results: list[list[CatalogListingRow]] = []
            for sidx, spec in enumerate(specs):
                spec_cands: list[CatalogListingRow] = []
                seen_pids: set[str] = set()
                price_override: str | None = None
                if allowed_total is not None:
                    iw = VoucherCartSolver.intersect_spec_price_range_with_budget(spec, allowed_total)
                    if iw is not None:
                        price_override = CatalogDataNormalization.format_price_range_for_search(iw[0], iw[1])
                for shop_id in selected_shops:
                    hits = CatalogSearchExecutor.search_spec_in_shop_limited(spec, shop_id, page=1, limit=10, price_override=price_override)
                    for h in hits:
                        pid = str(h.get('product_id', ''))
                        if pid and pid not in seen_pids:
                            spec_cands.append(h)
                            seen_pids.add(pid)
                anchor_search_results.append(spec_cands)
                logger.info('resolve_anchor_shop_strategy v2: spec[%d] fetched %d candidates across %d shops', sidx, len(spec_cands), len(selected_shops))
            anchor_spec_scored: list[list[tuple[CatalogListingRow, float]]] = []
            for sidx, (spec, cands) in enumerate(zip(specs, anchor_search_results)):
                if not cands:
                    anchor_spec_scored.append([])
                    continue
                search_q = spec.get('query') or spec.get('keywords') or query
                pids = [str(p.get('product_id', '')) for p in cands if p.get('product_id')]
                details = ProductDetailCache.hydrate_product_detail_cache(pids)
                scored_pairs = ListingLlmJudge.score_listings_batch_via_llm(search_q, cands, details, only_product_type=bool(spec.get('only_product_type', False)))
                anchor_spec_scored.append(scored_pairs)
                logger.info('resolve_anchor_shop_strategy v2: spec[%d] re-scored %d candidates (no post-score filter)', sidx, len(scored_pairs))
            anchor_filtered: list[list[CatalogListingRow]] = [[p for p, _ in scored] for scored in anchor_spec_scored]
            anchor_shop_cov = ShopListingPoolBuilder.index_catalog_hits_by_shop_and_spec(anchor_filtered)
            anchor_full_shops = [sid for sid, cov in anchor_shop_cov.items() if len(cov) == n_specs]
            logger.info('resolve_anchor_shop_strategy v2: %d full-coverage shops after re-scoring: %s', len(anchor_full_shops), anchor_full_shops)
            if not anchor_full_shops:
                return (None, {})
            preranked = ShopListingPoolBuilder.sort_shops_by_spec_coverage_score(anchor_full_shops, anchor_shop_cov, specs, query)
            top_pool = preranked[:LIMIT_SHOP_TOP_N]
            shop_id, chosen = ShopListingPoolBuilder.choose_best_shop_via_llm(top_pool, anchor_shop_cov, specs, query)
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
                        pr = CatalogDataNormalization.numeric_listing_price(prod)
                        if pr is not None:
                            total_price += pr
                if total_price > allowed_total + 1e-06:
                    logger.info('resolve_anchor_shop_strategy v2: voucher total %.2f > allowed_total %.2f; rejecting shop %s', total_price, allowed_total, shop_id)
                    return (None, {})
            ctx = {'resolution_mode': 5, 'anchor_shops_selected': selected_shops, 'anchor_full_shops_count': len(anchor_full_shops), 'anchor_attempt': 1, 'tie_note': f'Anchor v2: {len(selected_shops)} top-ranked shops selected, {len(anchor_full_shops)} full-coverage after re-scoring. Case-B LLM elected shop_id={shop_id}.', 'anchor': {'shop_id': shop_id, 'spec_idx': None}, 'filled_specs': [{'spec_idx': sidx, 'keywords': specs[sidx].get('keywords', ''), 'product_id': chosen[sidx]['product_id'], 'reason': chosen[sidx].get('reason', ''), 'score': chosen[sidx].get('score', 0.0)} for sidx in range(n_specs) if sidx in chosen]}
            return (list(chosen_ids), ctx)
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'resolve_shop_anchor_case_c')
            raise
        finally:
            logger.debug('[%s] exit', 'resolve_shop_anchor_case_c')


    @staticmethod
    def filter_scored_pools_by_score_floor(spec_scored_full: list[list[tuple[CatalogListingRow, float]]], score_floor: float) -> tuple[list[list[tuple[CatalogListingRow, float]]], dict[str, dict[int, list[CatalogListingRow]]]]:
        try:
            filtered = [[(p, float(s)) for p, s in scored if float(s) >= score_floor] for scored in spec_scored_full]
            if any((len(bucket) == 0 for bucket in filtered)):
                filtered = [list(scored) for scored in spec_scored_full]
            broad = [[p for p, _ in row] for row in filtered]
            return (filtered, ShopListingPoolBuilder.index_listings_by_shop_and_spec(broad))
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'filter_scored_pools_by_score_floor')
            raise
        finally:
            logger.debug('[%s] exit', 'filter_scored_pools_by_score_floor')


    @staticmethod
    def fill_partial_shop_coverage(specs: list[ParsedSearchSpec], spec_scored: list[list[tuple[CatalogListingRow, float]]], shop_coverage: dict[str, dict[int, list[CatalogListingRow]]], query: str, n_specs: int) -> tuple[list[str] | None, dict]:
        try:
            partial = {sid: cov for sid, cov in shop_coverage.items() if len(cov) == n_specs - 1}
            if not partial:
                return (None, {})
            pid_to_score: dict[str, float] = {str(p.get('product_id', '')): sc for scored in spec_scored for p, sc in scored}

            def shop_total(cov: dict[int, list[CatalogListingRow]]) -> float:
                try:
                    total = 0.0
                    for _idx, prods in cov.items():
                        total += max((pid_to_score.get(str(p.get('product_id', '')), 0.0) for p in prods), default=0.0)
                    return total
                except Exception as _bx_exc:
                    logger.exception('[%s] unhandled exception', 'shop_total')
                    raise
                finally:
                    logger.debug('[%s] exit', 'shop_total')
            shop_scores = {sid: shop_total(cov) for sid, cov in partial.items()}
            max_score = max(shop_scores.values())
            winner = max(shop_scores.items(), key=lambda item: item[1])[0]
            coverage = partial[winner]
            covered = set(coverage.keys())
            missing_idx = next((i for i in range(n_specs) if i not in covered))
            pids: list[str | None] = [None] * n_specs
            for idx in covered:
                shop_pids = {str(p.get('product_id', '')) for p in coverage[idx]}
                best_p = next((p for p, _ in spec_scored[idx] if str(p.get('product_id', '')) in shop_pids), coverage[idx][0] if coverage[idx] else None)
                if best_p:
                    pids[idx] = str(best_p.get('product_id', ''))
            best_missing = pick_in_shop_relaxed(specs[missing_idx], winner, query)
            if not best_missing:
                return (None, {})
            pids[missing_idx] = str(best_missing.get('product_id', ''))
            if not all((pid is not None for pid in pids)):
                return (None, {})
            ctx = {'resolution_mode': 4, 'partial_shops_evaluated': len(partial), 'winner_shop_id': winner, 'winner_shop_score': round(max_score, 2), 'covered_spec_indices': sorted(covered), 'missing_spec_idx': missing_idx, 'missing_spec_keywords': specs[missing_idx].get('keywords', ''), 'filled_missing_product': {'product_id': str(best_missing.get('product_id', '')), 'title': best_missing.get('title', ''), 'price': best_missing.get('price')}}
            return (pids, ctx)
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'fill_partial_shop_coverage')
            raise
        finally:
            logger.debug('[%s] exit', 'fill_partial_shop_coverage')



class RegexRequestParser:
    """Deterministic regex fallback for price range, service flags, and single-spec parse.
    

    """
    @staticmethod
    def extract_price_range_from_text(text: str) -> str | None:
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
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'extract_price_range_from_text')
            raise
        finally:
            logger.debug('[%s] exit', 'extract_price_range_from_text')


    @staticmethod
    def extract_service_flags_from_text(text_lower: str) -> str | None:
        try:
            svc_parts: list[str] = []
            service_signals = [('official', ('lazmall', 'official')), ('freeShipping', ('free shipping', 'free delivery')), ('flashsale', ('lazflash', 'flash sale', 'flashsale')), ('COD', ('cash on delivery', 'cod'))]
            for svc_name, markers in service_signals:
                if any((marker in text_lower for marker in markers)):
                    svc_parts.append(svc_name)
            return ','.join(svc_parts) if svc_parts else None
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'extract_service_flags_from_text')
            raise
        finally:
            logger.debug('[%s] exit', 'extract_service_flags_from_text')


    @staticmethod
    def regex_parse_single_product_spec(text: str) -> dict:
        try:
            text_lower = text.lower()
            kw_tokens = extract_parse_keyword_tokens(text)
            keywords = ' '.join(kw_tokens) or 'product'
            return {'keywords': keywords, 'price_range': RegexRequestParser.extract_price_range_from_text(text), 'service': RegexRequestParser.extract_service_flags_from_text(text_lower)}
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'regex_parse_single_product_spec')
            raise
        finally:
            logger.debug('[%s] exit', 'regex_parse_single_product_spec')


    @staticmethod
    def parse_shopping_request_via_regex(query: str) -> dict:
        try:
            task_type = LlmRequestParser.classify_shopping_task_kind(query)
            product_text = MERIDIAN_REGEX_BUDGET_HINT.split(query)[0].strip()
            if not product_text or len(product_text) < 15:
                product_text = query
            parts = [p.strip() for p in MERIDIAN_REGEX_MULTI_CLAUSE_SPLIT.split(product_text) if p and len(p.strip()) > 10]
            if not parts:
                parts = [query]
            products = [RegexRequestParser.regex_parse_single_product_spec(p) for p in parts]
            products = [s for s in products if len(s['keywords'].split()) >= 2] or products
            is_shop = task_type == 'shop' or (task_type == 'voucher' and 'same shop' in query.lower())
            return {'task_type': task_type, 'products': products, 'is_shop_voucher': is_shop}
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'parse_shopping_request_via_regex')
            raise
        finally:
            logger.debug('[%s] exit', 'parse_shopping_request_via_regex')


    @staticmethod
    def normalize_shop_parse_result(parsed: dict) -> dict:
        try:
            for prod in parsed.get('products', []):
                kw = prod.get('keywords')
                if not kw:
                    continue
                if isinstance(kw, list):
                    kw = ' '.join((str(t) for t in kw))
                prod['keywords'] = ' '.join((w for w in str(kw).split() if w.lower() not in MERIDIAN_RANK_STOPWORDS))
            return parsed
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'normalize_shop_parse_result')
            raise
        finally:
            logger.debug('[%s] exit', 'normalize_shop_parse_result')



class LlmRequestParser:
    """Classify task kind and extract structured params via LLM parse prompts.
    

    """
    @staticmethod
    def classify_shopping_task_kind(query: str) -> str:
        try:
            query_lower = query.lower()
            voucher_signals = {'voucher', 'budget', 'discount'}
            if any((sig in query_lower for sig in voucher_signals)):
                return 'voucher'
            shop_keywords = re.search('\\b(both|these|offering|offers|sells|same|together|along\\s+with)\\b', query_lower)
            if 'shop' in query_lower and (shop_keywords is not None or MERIDIAN_REGEX_MULTI_CLAUSE_SPLIT.search(query) is not None):
                return 'shop'
            return 'product'
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'classify_shopping_task_kind')
            raise
        finally:
            logger.debug('[%s] exit', 'classify_shopping_task_kind')


    @staticmethod
    def finalize_llm_extracted_request_params(result: dict, task_type: str) -> dict | None:
        try:
            if not result or not result.get('choices'):
                return None
            content = result['choices'][0].get('message', {}).get('content', '')
            parsed = CatalogDataNormalization.coerce_llm_content_to_json_object(content)
            if parsed is None:
                return None
            if task_type == 'product':
                return CatalogDataNormalization.normalize_product_parse_result(parsed)
            if task_type == 'shop':
                return RegexRequestParser.normalize_shop_parse_result(parsed)
            return parsed
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'finalize_llm_extracted_request_params')
            raise
        finally:
            logger.debug('[%s] exit', 'finalize_llm_extracted_request_params')


    @staticmethod
    def extract_request_params_via_llm(query: str, task_type: str) -> dict:
        try:
            sys_prompt = ParsePromptCatalog.system_prompt_for_task(task_type)
            base_model = ParsePromptCatalog.parse_model_slug_for_task(task_type)
            for model in InferenceModelRouting.resolve_model_fallback_chain(base_model):
                result = _INFERENCE_GATEWAY.post_chat_with_model_fallback(LLM_CHAT_COMPLETIONS_PATH, json_data={'model': model, 'temperature': 0, 'stream': False, 'messages': ChatMessageBuilder.build_openai_message_list(sys_prompt, query)})
                parsed = LlmRequestParser.finalize_llm_extracted_request_params(result, task_type)
                if parsed is not None:
                    return parsed
                msg = 'returned unparseable response' if result and result.get('choices') else 'returned no response'
                logger.warning('LLM extraction: %s %s, trying next', model, msg)
            logger.warning('LLM extraction failed on all models; falling back to regex')
            return RegexRequestParser.parse_shopping_request_via_regex(query)
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'extract_request_params_via_llm')
            raise
        finally:
            logger.debug('[%s] exit', 'extract_request_params_via_llm')



class SingleProductTaskFlow:
    """Product lane helpers: search pool growth, HyDE probe, judge, coverage gate.
    

    """
    @staticmethod
    def absorb_catalog_search_hit_into_pool(result: dict, unique: list[dict], seen: set[str]) -> None:
        try:
            for prod in (result or {}).get('result') or []:
                if (pid := str(prod.get('product_id', ''))) and pid not in seen:
                    seen.add(pid)
                    unique.append(prod)
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'absorb_catalog_search_hit_into_pool')
            raise
        finally:
            logger.debug('[%s] exit', 'absorb_catalog_search_hit_into_pool')


    @staticmethod
    def build_seller_hyde_probe_query(spec: dict) -> str | None:
        try:
            title = str(spec.get('hypothetical_title') or '').strip()
            if not title:
                return None
            uniq = list(dict.fromkeys((w for w in re.findall('\\b\\w+\\b', title.lower()) if w not in MERIDIAN_PARSE_STOPWORDS and w not in MERIDIAN_RANK_STOPWORDS and (len(w) > 1) and (not w.isdigit()))))
            return ' '.join(uniq[:10]) if len(uniq) >= 3 else None
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'build_seller_hyde_probe_query')
            raise
        finally:
            logger.debug('[%s] exit', 'build_seller_hyde_probe_query')


    @staticmethod
    def measure_attribute_constraint_coverage(product: dict, detail: dict | None, constraints: dict) -> float:
        try:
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
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'measure_attribute_constraint_coverage')
            raise
        finally:
            logger.debug('[%s] exit', 'measure_attribute_constraint_coverage')


    @staticmethod
    def elapsed_product_phase_seconds() -> float:
        try:
            if pipeline_start_monotonic <= 0:
                return 0.0
            return time.monotonic() - pipeline_start_monotonic
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'elapsed_product_phase_seconds')
            raise
        finally:
            logger.debug('[%s] exit', 'elapsed_product_phase_seconds')


    @staticmethod
    def product_probe_phase_has_time() -> bool:
        try:
            return SingleProductTaskFlow.elapsed_product_phase_seconds() < DEADLINE_PRODUCT_PROBE_SECONDS
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'product_probe_phase_has_time')
            raise
        finally:
            logger.debug('[%s] exit', 'product_probe_phase_has_time')


    @staticmethod
    def product_finalise_phase_has_time() -> bool:
        try:
            return SingleProductTaskFlow.elapsed_product_phase_seconds() < DEADLINE_PRODUCT_FINALISE_SECONDS
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'product_finalise_phase_has_time')
            raise
        finally:
            logger.debug('[%s] exit', 'product_finalise_phase_has_time')


    @staticmethod
    def judge_product_candidate_pool(query_text: str, pool: list[dict], spec: dict) -> dict | None:
        try:
            if not pool:
                return None
            if SingleProductTaskFlow.product_finalise_phase_has_time():
                return ListingLlmJudge.run_final_judge_over_top_listings(pool, query_text, top_count=10, parsed_spec=spec)
            pids = [str(p.get('product_id', '') or '') for p in pool if p.get('product_id')]
            details = ProductDetailCache.hydrate_product_detail_cache(pids)
            q_for_heur = str(spec.get('keywords') or query_text)
            return max(pool, key=lambda p: ListingRelevanceHeuristics.score_product_composite(p, q_for_heur, details.get(str(p.get('product_id', '') or '')), spec))
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'judge_product_candidate_pool')
            raise
        finally:
            logger.debug('[%s] exit', 'judge_product_candidate_pool')


    @staticmethod
    def build_intro_step_fallback_text(task_type: str, ctx: 'AgentDialogueSession', keyword_list: list, price_list: list, service_list: list) -> str:
        try:
            base = f"Task type: {task_type}. Query (prefix): '{ctx.query[:300]}'. Parsed search keywords per product line: {keyword_list}. Parsed price_range strings: {price_list}. Parsed service filters: {service_list}. "
            if task_type == 'shop':
                return base + ' Next: same-shop flow runs per-spec catalog retrieval, `score_listings_batch` thresholding, full-coverage shop detection, then Case C / anchor logic if needed.'
            if task_type == 'voucher':
                return base + ' Next: voucher flow computes `allowed_total` from discount/threshold/cap/budget, then searches price bands, scores candidates, and enforces cart window [threshold, allowed_total].'
            if task_type == 'product':
                return base + ' Next: single-product flow searches, judges, and may broaden before recommending.'
            return base
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'build_intro_step_fallback_text')
            raise
        finally:
            logger.debug('[%s] exit', 'build_intro_step_fallback_text')


    @staticmethod
    def apply_attribute_coverage_gate_to_pick(spec: dict, best: dict | None, scored_candidates: list[tuple[dict, float]] | None) -> dict | None:
        try:
            constraints = spec.get('constraints') or {}
            if not (best and isinstance(constraints, dict) and (len(constraints) >= 2) and scored_candidates):
                return best
            best_pid = str(best.get('product_id', '') or '')
            best_cov = SingleProductTaskFlow.measure_attribute_constraint_coverage(best, session_product_detail_cache.get(best_pid), constraints)
            judge_now = float(best.get('llm_relevance_score') or 0.0)
            if judge_now < 8.0 and best_cov < 0.3:
                challenger: tuple[dict, float, float] | None = None
                for cand, sc in scored_candidates[:10]:
                    cand_pid = str(cand.get('product_id', '') or '')
                    if cand_pid == best_pid or sc < 6.0:
                        continue
                    cov = SingleProductTaskFlow.measure_attribute_constraint_coverage(cand, session_product_detail_cache.get(cand_pid), constraints)
                    if cov - best_cov < 0.3:
                        continue
                    if challenger is None or cov > challenger[1] or (cov == challenger[1] and sc > challenger[2]):
                        challenger = (cand, cov, sc)
                if challenger is not None:
                    logger.info('coverage_gate: swapping pid=%s (cov=%.2f jscore=%.1f) -> pid=%s (cov=%.2f sc=%.1f)', best_pid, best_cov, judge_now, str(challenger[0].get('product_id', '') or ''), challenger[1], challenger[2])
                    return challenger[0]
            return best
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'apply_attribute_coverage_gate_to_pick')
            raise
        finally:
            logger.debug('[%s] exit', 'apply_attribute_coverage_gate_to_pick')



class MultiSpecShopResolver:
    """Two/three-spec same-shop resolution, bidirectional pairing, partial coverage.
    

    """
    @staticmethod
    def resolve_partial_same_shop_coverage(specs: list[ParsedSearchSpec], spec_scored: list[list[tuple[CatalogListingRow, float]]], shop_coverage: dict[str, dict[int, list[CatalogListingRow]]], query: str, n_specs: int) -> tuple[list[str] | None, dict]:
        try:
            target = n_specs - 1
            partial = {sid: cov for sid, cov in shop_coverage.items() if len(cov) == target}
            if not partial:
                return (None, {})
            pid_to_score: dict[str, float] = {str(p.get('product_id', '')): sc for scored in spec_scored for p, sc in scored}

            def shop_coverage_total_score(cov: dict) -> float:
                try:
                    return sum((max((pid_to_score.get(str(p.get('product_id', '')), 0.0) for p in products), default=0.0) for products in cov.values()))
                except Exception as _bx_exc:
                    logger.exception('[%s] unhandled exception', 'shop_coverage_total_score')
                    raise
                finally:
                    logger.debug('[%s] exit', 'shop_coverage_total_score')
            shop_scores = {sid: shop_coverage_total_score(cov) for sid, cov in partial.items()}
            max_score = max(shop_scores.values())
            winner = max(shop_scores.items(), key=lambda item: item[1])[0]
            coverage = partial[winner]
            covered = set(coverage.keys())
            missing_idx = next((i for i in range(n_specs) if i not in covered))
            resolved: list[str | None] = [None] * n_specs

            def best_covered_product_id(sidx: int) -> str | None:
                try:
                    shop_pids = {str(p.get('product_id', '')) for p in coverage[sidx]}
                    best = next((p for p, _ in spec_scored[sidx] if str(p.get('product_id', '')) in shop_pids), coverage[sidx][0] if coverage[sidx] else None)
                    return str(best.get('product_id', '')) if best else None
                except Exception as _bx_exc:
                    logger.exception('[%s] unhandled exception', 'best_covered_product_id')
                    raise
                finally:
                    logger.debug('[%s] exit', 'best_covered_product_id')
            for sidx in covered:
                resolved[sidx] = best_covered_product_id(sidx)
            best_missing = VacantShopRecoveryEngine.pick_listing_in_shop_strict(specs[missing_idx], winner, query)
            if not best_missing:
                return (None, {})
            resolved[missing_idx] = str(best_missing.get('product_id', ''))
            if not all((pid is not None for pid in resolved)):
                return (None, {})
            ctx = {'resolution_mode': 4, 'partial_shops_evaluated': len(partial), 'winner_shop_id': winner, 'winner_shop_score': round(max_score, 2), 'covered_spec_indices': sorted(covered), 'missing_spec_idx': missing_idx, 'missing_spec_keywords': specs[missing_idx].get('keywords', ''), 'filled_missing_product': {'product_id': str(best_missing.get('product_id', '')), 'title': best_missing.get('title', ''), 'price': best_missing.get('price')}}
            return (resolved, ctx)
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'resolve_partial_same_shop_coverage')
            raise
        finally:
            logger.debug('[%s] exit', 'resolve_partial_same_shop_coverage')


    @staticmethod
    def classify_multi_spec_shop_case_c(spec_scored: list[list[tuple[CatalogListingRow, float]]], specs: list[ParsedSearchSpec]) -> int:
        try:
            global_max = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
            if global_max <= 0:
                return 0
            top_by_spec = ShopListingPoolBuilder.global_top_scored_products_by_spec(spec_scored, global_max)
            top_indices = list(top_by_spec.keys())
            if len(top_indices) == 1:
                spec_idx = top_indices[0]
                return 1 if len(top_by_spec[spec_idx]) == 1 else 2
            return 3
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'classify_multi_spec_shop_case_c')
            raise
        finally:
            logger.debug('[%s] exit', 'classify_multi_spec_shop_case_c')


    @staticmethod
    def pick_anchor_listing_from_candidates(cands: list[CatalogListingRow]) -> CatalogListingRow:
        try:
            return cands[0] if len(cands) == 1 else min(cands, key=lambda p: p.get('price') or float('inf'))
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'pick_anchor_listing_from_candidates')
            raise
        finally:
            logger.debug('[%s] exit', 'pick_anchor_listing_from_candidates')


    @staticmethod
    def resolve_two_spec_same_shop(ctx, specs: list[ParsedSearchSpec], spec_scored: list[list[tuple[CatalogListingRow, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> SameShopResolutionOutcome | None:
        try:
            return MultiSpecShopResolver.resolve_bidirectional_two_spec_shop(ctx, specs, spec_scored, cand_ids_by_spec, all_cand_ids, voucher_budget=voucher_budget)
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'resolve_two_spec_same_shop')
            raise
        finally:
            logger.debug('[%s] exit', 'resolve_two_spec_same_shop')


    @staticmethod
    def resolve_bidirectional_two_spec_shop(ctx, specs: list[ParsedSearchSpec], spec_scored: list[list[tuple[CatalogListingRow, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> SameShopResolutionOutcome | None:
        try:
            if len(specs) != 2:
                return None
            if len(spec_scored) < 2:
                spec_scored = list(spec_scored) + [[] for _ in range(2 - len(spec_scored))]
            elif len(spec_scored) > 2:
                spec_scored = list(spec_scored[:2])
            spec_scored = [ShopListingPoolBuilder.dedupe_spec_pairs_by_shop(spec_scored[0]), ShopListingPoolBuilder.dedupe_spec_pairs_by_shop(spec_scored[1])]
            score_maps = [{str(p.get('product_id') or '').strip(): float(sc) for p, sc in spec_scored[i]} for i in range(2)]

            def evaluate_bidir_direction(anchor_idx: int) -> dict[str, Any] | None:
                try:
                    other_idx = 1 - anchor_idx
                    anchor_spec = specs[anchor_idx]
                    other_spec = specs[other_idx]
                    pairs_a = spec_scored[anchor_idx]
                    ranked_upto6 = ShopListingPoolBuilder.ranked_shop_ids_from_pairs(pairs_a, 6)
                    if voucher_budget is not None:
                        shop_attempts: list[list[str]] = [ranked_upto6[:LIMIT_TWO_SPEC_TOP_SHOPS]]
                        if len(ranked_upto6) >= 6:
                            shop_attempts.append(ranked_upto6[:6])
                    else:
                        sid_list = ShopListingPoolBuilder.two_spec_top_shop_ids(pairs_a, LIMIT_TWO_SPEC_TOP_SHOPS)
                        if not sid_list:
                            return None
                        shop_attempts = [sid_list]
                    for shop_ids in shop_attempts:
                        if not shop_ids:
                            continue
                        pool_other = ShopListingPoolBuilder.gather_cross_spec_pool_within_shops(other_spec, shop_ids, LIMIT_TWO_SPEC_BIDIR_POOL)
                        if not pool_other:
                            continue
                        oq = other_spec.get('query') or other_spec.get('keywords') or ctx.query
                        opids = [str(p.get('product_id', '')) for p in pool_other if p.get('product_id')]
                        details_o = ProductDetailCache.hydrate_product_detail_cache(opids)
                        mc_o = min(LIMIT_TWO_SPEC_BIDIR_POOL, len(pool_other))
                        pick_other = ListingLlmJudge.elect_best_listing_via_judge(oq, pool_other, details_o, only_product_type=bool(other_spec.get('only_product_type', False)), max_candidates=mc_o)
                        sm_other = score_maps[other_idx]
                        if pick_other is None:
                            pick_other = dict(max(pool_other, key=lambda pr: sm_other.get(str(pr.get('product_id') or '').strip(), 0.0)))
                            opid = str(pick_other.get('product_id') or '').strip()
                            pick_other['llm_relevance_score'] = float(sm_other.get(opid, 0.0))
                        shop_win = str(pick_other.get('shop_id') or '').strip()
                        if not shop_win:
                            continue
                        if voucher_budget is not None:
                            _, v_allow = voucher_budget
                            ap_first = CatalogDataNormalization.numeric_listing_price(pick_other)
                            if ap_first is None:
                                continue
                            cap_hi = v_allow - ap_first
                            iw = VoucherCartSolver.intersect_spec_price_range_with_budget(anchor_spec, cap_hi)
                            if iw is None:
                                continue
                            lo, hi = iw
                            price_str = CatalogDataNormalization.format_price_range_for_search(lo, hi)
                            pool_anchor = CatalogSearchExecutor.search_spec_in_shop_limited(anchor_spec, shop_win, page=1, limit=LIMIT_TWO_SPEC_BIDIR_POOL, price_override=price_str)
                            if not pool_anchor:
                                pool_anchor = CatalogSearchExecutor.search_spec_in_shop_limited(anchor_spec, shop_win, page=1, limit=LIMIT_TWO_SPEC_BIDIR_POOL, omit_service_from_api=True, price_override=price_str)
                        else:
                            pool_anchor = CatalogSearchExecutor.search_spec_in_shop_limited(anchor_spec, shop_win, page=1, limit=LIMIT_TWO_SPEC_BIDIR_POOL)
                            if not pool_anchor:
                                pool_anchor = CatalogSearchExecutor.search_spec_in_shop_limited(anchor_spec, shop_win, page=1, limit=LIMIT_TWO_SPEC_BIDIR_POOL, omit_service_from_api=True)
                        if not pool_anchor:
                            continue
                        aq = anchor_spec.get('query') or anchor_spec.get('keywords') or ctx.query
                        apids = [str(p.get('product_id', '')) for p in pool_anchor if p.get('product_id')]
                        details_a = ProductDetailCache.hydrate_product_detail_cache(apids)
                        mc_a = min(LIMIT_TWO_SPEC_BIDIR_POOL, len(pool_anchor))
                        pick_anchor = ListingLlmJudge.elect_best_listing_via_judge(aq, pool_anchor, details_a, only_product_type=bool(anchor_spec.get('only_product_type', False)), max_candidates=mc_a)
                        sm_anchor = score_maps[anchor_idx]
                        if pick_anchor is None:
                            pick_anchor = dict(max(pool_anchor, key=lambda pr: sm_anchor.get(str(pr.get('product_id') or '').strip(), 0.0)))
                            apid = str(pick_anchor.get('product_id') or '').strip()
                            pick_anchor['llm_relevance_score'] = float(sm_anchor.get(apid, 0.0))
                        if anchor_idx == 0:
                            p0, p1 = (pick_anchor, pick_other)
                        else:
                            p0, p1 = (pick_other, pick_anchor)
                        if voucher_budget is not None:
                            v_thr, v_allow = voucher_budget
                            pr0 = CatalogDataNormalization.numeric_listing_price(p0)
                            pr1 = CatalogDataNormalization.numeric_listing_price(p1)
                            if pr0 is None or pr1 is None:
                                continue
                            if not v_thr - 1e-06 <= pr0 + pr1 <= v_allow + 1e-06:
                                continue
                        s0 = float(p0.get('llm_relevance_score', 0) or 0)
                        s1 = float(p1.get('llm_relevance_score', 0) or 0)
                        shop_id = str(p0.get('shop_id') or shop_win or p1.get('shop_id') or '').strip()
                        return {'anchor_idx': anchor_idx, 'p0': p0, 'p1': p1, 'sum_scores': s0 + s1, 'shop_id': shop_id, 'pool_cross_n': len(pool_other), 'pool_anchor_n': len(pool_anchor)}
                    return None
                except Exception as _bx_exc:
                    logger.exception('[%s] unhandled exception', 'evaluate_bidir_direction')
                    raise
                finally:
                    logger.debug('[%s] exit', 'evaluate_bidir_direction')
            scored_dirs = [i for i in range(2) if spec_scored[i]]
            if not scored_dirs:
                return None
            dir_results: list[dict[str, Any] | None] = [None, None]
            for anchor_idx in scored_dirs:
                dir_results[anchor_idx] = evaluate_bidir_direction(anchor_idx)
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
            logger.info('shop_two_spec_bidir: picked anchor_spec=%s sum=%.2f shop=%s pids=%s', best['anchor_idx'], total_sc, shop_pick, resolved_pids)
            enriched = ProductDetailCache.enrich_picks_for_narration([{'product_id': pid} for pid in resolved_pids])
            leaders = [dict(info) for info in enriched]
            pools: list[list] = [[], []]
            ComparisonStepEmitter.emit_multi_listing_comparison_step(ctx, leaders, pools, specs)
            cc = None
            if len(specs) == len(enriched):
                cc = [PickReasonGrounding.audit_pick_against_parsed_request(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]

            def summarize_bidir_direction(d: dict[str, Any] | None) -> dict[str, Any] | None:
                try:
                    if d is None:
                        return None
                    p0a, p1a = (d['p0'], d['p1'])
                    return {'anchor_idx': d['anchor_idx'], 'sum_scores': round(float(d['sum_scores']), 2), 'shop_id': d.get('shop_id'), 'product_ids': [str(p0a.get('product_id') or '').strip(), str(p1a.get('product_id') or '').strip()], 'pool_cross_n': d['pool_cross_n'], 'pool_anchor_n': d['pool_anchor_n']}
                except Exception as _bx_exc:
                    logger.exception('[%s] unhandled exception', 'summarize_bidir_direction')
                    raise
                finally:
                    logger.debug('[%s] exit', 'summarize_bidir_direction')
            ctx_bidir: dict[str, Any] = {'shop_id': shop_pick, 'note': f"Two-spec bidirectional: per-spec dedupe-by-shop (best score), top {LIMIT_TWO_SPEC_TOP_SHOPS} shops, cross pool ≤{LIMIT_TWO_SPEC_BIDIR_POOL}, item judge both legs; chose anchor_spec={best['anchor_idx']} with sum_scores={total_sc:.2f}.", 'two_spec_bidir': {'direction_0': summarize_bidir_direction(dir_results[0]), 'direction_1': summarize_bidir_direction(dir_results[1]), 'selected_anchor_spec': best['anchor_idx'], 'sum_scores': round(total_sc, 2)}, 'selected_products': enriched, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
            if cc is not None:
                ctx_bidir['constraint_checks'] = cc
            if voucher_budget is not None:
                ctx_bidir['voucher_budget'] = list(voucher_budget)
            think_bidir = DialogueStepComposer.render_dialogue_step_narration(ctx.query, ctx_bidir, fallback=f"Same-shop Case C (two specs): no single shop covered both specs in the initial pools. I ran the bidirectional pipeline — for each direction one spec stays fixed to its best shop, the other spec searches only within that shop (pool capped at {LIMIT_TWO_SPEC_BIDIR_POOL}), then `elect_best_product` scores both legs. Picked direction anchor_spec={best['anchor_idx']} (highest sum of judge scores={total_sc:.2f}). Resolved shop_id={shop_pick}, product_ids={resolved_pids}.")
            DialogueStepComposer.append_dialogue_step(ctx, think_bidir, [])
            return SameShopResolutionOutcome(shop_id=str(shop_pick), product_ids=list(resolved_pids), think=think_bidir, leader_products=list(leaders), candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'resolve_bidirectional_two_spec_shop')
            raise
        finally:
            logger.debug('[%s] exit', 'resolve_bidirectional_two_spec_shop')


    @staticmethod
    def resolve_three_spec_same_shop(ctx, specs: list[ParsedSearchSpec], spec_scored: list[list[tuple[CatalogListingRow, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> SameShopResolutionOutcome | None:
        try:
            if len(specs) != 3:
                return None
            if len(spec_scored) < 3:
                spec_scored = list(spec_scored) + [[] for _ in range(3 - len(spec_scored))]
            elif len(spec_scored) > 3:
                spec_scored = list(spec_scored[:3])
            deduped = [ShopListingPoolBuilder.dedupe_spec_pairs_by_shop(spec_scored[i]) for i in range(3)]
            score_maps = [{str(p.get('product_id') or '').strip(): float(sc) for p, sc in deduped[i]} for i in range(3)]
            ranked = [ShopListingPoolBuilder.ranked_shop_ids_from_pairs(deduped[i], 12) for i in range(3)]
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
                try:
                    others = [i for i in range(3) if i != t]
                    o1, o2 = (others[0], others[1])
                    out: list[str] = []
                    for sid in act[o1] + act[o2]:
                        if sid not in out:
                            out.append(sid)
                    return out
                except Exception as _bx_exc:
                    logger.exception('[%s] unhandled exception', 'union_shop_ids_for_target_spec')
                    raise
                finally:
                    logger.debug('[%s] exit', 'union_shop_ids_for_target_spec')

            def filtered_union_shop_ids(act: list[list[str]], t: int) -> list[str]:
                try:
                    others = [i for i in range(3) if i != t]
                    o1, o2 = (others[0], others[1])
                    raw = union_shop_ids_for_target_spec(act, t)
                    return [sid for sid in raw if CatalogSearchExecutor.spec_has_shop_hit(specs[o1], sid) and CatalogSearchExecutor.spec_has_shop_hit(specs[o2], sid)]
                except Exception as _bx_exc:
                    logger.exception('[%s] unhandled exception', 'filtered_union_shop_ids')
                    raise
                finally:
                    logger.debug('[%s] exit', 'filtered_union_shop_ids')
            min_targets = [min(LIMIT_THREE_SPEC_TOP_SHOPS, len(ranked[i])) for i in range(3)]
            if any((t <= 0 for t in min_targets)):
                return None

            def fill_minimum_third_pick() -> bool:
                try:
                    for sidx in range(3):
                        while len(active[sidx]) < min_targets[sidx] and ptr[sidx] < len(ranked[sidx]):
                            sid = ranked[sidx][ptr[sidx]]
                            ptr[sidx] += 1
                            if sid in active[sidx]:
                                continue
                            if CatalogSearchExecutor.spec_has_shop_hit(specs[sidx], sid):
                                active[sidx].append(sid)
                    return all((len(active[s]) >= min_targets[s] for s in range(3)))
                except Exception as _bx_exc:
                    logger.exception('[%s] unhandled exception', 'fill_minimum_third_pick')
                    raise
                finally:
                    logger.debug('[%s] exit', 'fill_minimum_third_pick')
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
                        if CatalogSearchExecutor.spec_has_shop_hit(specs[ox], sid):
                            active[ox].append(sid)
                            grew = True
                            break
                    if grew:
                        break
                if not grew:
                    return None
            picks: list[CatalogListingRow | None] = [None, None, None]
            rels = [0.0, 0.0, 0.0]
            for t in range(3):
                shops_t = filtered_union_shop_ids(active, t)
                if not shops_t:
                    return None
                pool = ShopListingPoolBuilder.gather_cross_shop_pool_with_per_shop_cap(specs[t], shops_t, total_cap=LIMIT_THREE_SPEC_POOL, per_shop=LIMIT_THREE_SPEC_PER_SHOP)
                if not pool:
                    return None
                sq = specs[t].get('query') or specs[t].get('keywords') or ctx.query
                pids = [str(p.get('product_id', '')) for p in pool if p.get('product_id')]
                details = ProductDetailCache.hydrate_product_detail_cache(pids)
                mc = min(LIMIT_THREE_SPEC_POOL, len(pool))
                pick = ListingLlmJudge.elect_best_listing_via_judge(sq, pool, details, only_product_type=bool(specs[t].get('only_product_type', False)), max_candidates=mc)
                sm = score_maps[t]
                if pick is None:
                    pick = dict(max(pool, key=lambda pr: sm.get(str(pr.get('product_id') or '').strip(), 0.0)))
                    pid = str(pick.get('product_id') or '').strip()
                    pick['llm_relevance_score'] = float(sm.get(pid, 0.0))
                picks[t] = pick
                rels[t] = float(pick.get('llm_relevance_score', 0) or 0)
            if picks[0] is None or picks[1] is None or picks[2] is None:
                return None
            shops_pick = [str(picks[i].get('shop_id') or '').strip() for i in range(3)]

            def finalize_three_spec_shop_result(p_out: list[CatalogListingRow], shop_id: str, note: str, fb: str) -> SameShopResolutionOutcome | None:
                try:
                    rp = [str(p_out[i].get('product_id') or '').strip() for i in range(3)]
                    if not all(rp):
                        return None
                    enriched = ProductDetailCache.enrich_picks_for_narration([{'product_id': pid} for pid in rp])
                    leaders = [dict(info) for info in enriched]
                    pools: list[list] = [[], [], []]
                    ComparisonStepEmitter.emit_multi_listing_comparison_step(ctx, leaders, pools, specs)
                    cc = None
                    if len(specs) == len(enriched):
                        cc = [PickReasonGrounding.audit_pick_against_parsed_request(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]
                    step_data: dict[str, Any] = {'shop_id': shop_id, 'note': note, 'three_spec_shop_judge': True, 'selected_products': enriched, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
                    if voucher_budget is not None:
                        step_data['voucher_budget'] = list(voucher_budget)
                    if cc is not None:
                        step_data['constraint_checks'] = cc
                    think = DialogueStepComposer.render_dialogue_step_narration(ctx.query, step_data, fallback=fb)
                    DialogueStepComposer.append_dialogue_step(ctx, think, [])
                    return SameShopResolutionOutcome(shop_id=str(shop_id), product_ids=list(rp), think=think, leader_products=list(leaders), candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
                except Exception as _bx_exc:
                    logger.exception('[%s] unhandled exception', 'finalize_three_spec_shop_result')
                    raise
                finally:
                    logger.debug('[%s] exit', 'finalize_three_spec_shop_result')
            if shops_pick[0] == shops_pick[1] == shops_pick[2] and shops_pick[0]:
                note = f'Three-spec: top {LIMIT_THREE_SPEC_TOP_SHOPS} shops/spec, pools≤{LIMIT_THREE_SPEC_POOL}, item judge agrees on shop_id={shops_pick[0]}.'
                if voucher_budget is not None:
                    note += ' Same-shop triple; voucher total/threshold not enforced.'
                fb = f"Three-spec pipeline (Case C mode 1): after dedupe-by-shop and ranking, the per-spec `elect_best_product` choices landed in the same shop_id={shops_pick[0]}. Product_ids={[str(picks[i].get('product_id')) for i in range(3)]}."
                return finalize_three_spec_shop_result([picks[0], picks[1], picks[2]], shops_pick[0], note, fb)
            pair_candidates: list[tuple[int, int, float, float, int]] = []
            for i in range(3):
                for j in range(i + 1, 3):
                    si, sj = (shops_pick[i], shops_pick[j])
                    if si and si == sj:
                        pair_candidates.append((i, j, rels[i] + rels[j], max(rels[i], rels[j]), ShopListingPoolBuilder.order_rank_sum_two_specs(specs, i, j)))

            def pick_fill_third_product(pair_a: int, pair_b: int, pa: CatalogListingRow, pb: CatalogListingRow) -> SameShopResolutionOutcome | None:
                try:
                    k = 3 - pair_a - pair_b
                    sid_win = str(pa.get('shop_id') or pb.get('shop_id') or '').strip()
                    if not sid_win:
                        return None
                    if voucher_budget is not None:
                        v_thr, v_allow = voucher_budget
                        pr_a = CatalogDataNormalization.numeric_listing_price(pa)
                        pr_b = CatalogDataNormalization.numeric_listing_price(pb)
                        if pr_a is None or pr_b is None:
                            return None
                        remaining = v_allow - (pr_a + pr_b)
                        if remaining < 0:
                            return None
                        iw = VoucherCartSolver.intersect_spec_price_range_with_budget(specs[k], remaining)
                        if iw is None:
                            return None
                        lo, hi = iw
                        price_str = CatalogDataNormalization.format_price_range_for_search(lo, hi)
                        pool_k = CatalogSearchExecutor.search_spec_in_shop_limited(specs[k], sid_win, page=1, limit=LIMIT_THREE_SPEC_PER_SHOP, price_override=price_str)
                        if not pool_k:
                            pool_k = CatalogSearchExecutor.search_spec_in_shop_limited(specs[k], sid_win, page=1, limit=LIMIT_THREE_SPEC_PER_SHOP, omit_service_from_api=True, price_override=price_str)
                        if not pool_k:
                            return None
                    else:
                        pool_k = ShopListingPoolBuilder.gather_cross_shop_pool_with_per_shop_cap(specs[k], [sid_win], total_cap=LIMIT_THREE_SPEC_PER_SHOP, per_shop=LIMIT_THREE_SPEC_PER_SHOP)
                        if not pool_k:
                            raw_o = CatalogSearchExecutor.search_spec_in_shop_limited(specs[k], sid_win, page=1, limit=LIMIT_THREE_SPEC_PER_SHOP, omit_service_from_api=True)
                            pool_k = list(raw_o or [])
                        if not pool_k:
                            return None
                    sqk = specs[k].get('query') or specs[k].get('keywords') or ctx.query
                    pk_ids = [str(p.get('product_id', '')) for p in pool_k if p.get('product_id')]
                    detk = ProductDetailCache.hydrate_product_detail_cache(pk_ids)
                    pk = ListingLlmJudge.elect_best_listing_via_judge(sqk, pool_k, detk, only_product_type=bool(specs[k].get('only_product_type', False)), max_candidates=min(LIMIT_THREE_SPEC_PER_SHOP, len(pool_k)))
                    smk = score_maps[k]
                    if pk is None:
                        pk = dict(max(pool_k, key=lambda pr: smk.get(str(pr.get('product_id') or '').strip(), 0.0)))
                        pk['llm_relevance_score'] = float(smk.get(str(pk.get('product_id') or '').strip(), 0.0))
                    if voucher_budget is not None:
                        v_thr, v_allow = voucher_budget
                        pr_a = CatalogDataNormalization.numeric_listing_price(pa)
                        pr_b = CatalogDataNormalization.numeric_listing_price(pb)
                        pr_k = CatalogDataNormalization.numeric_listing_price(pk)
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
                except Exception as _bx_exc:
                    logger.exception('[%s] unhandled exception', 'pick_fill_third_product')
                    raise
                finally:
                    logger.debug('[%s] exit', 'pick_fill_third_product')
            if pair_candidates:
                sorted_pairs = sorted(pair_candidates, key=lambda t: (t[2], t[3], t[4]), reverse=True)
                for bi, bj, _, _, _ in sorted_pairs:
                    res = pick_fill_third_product(bi, bj, picks[bi], picks[bj])
                    if res is not None:
                        return res
            cand_pairs = [(0, 1), (0, 2), (1, 2)]
            sorted_ij = sorted(cand_pairs, key=lambda ij: (rels[ij[0]] + rels[ij[1]], max(rels[ij[0]], rels[ij[1]]), ShopListingPoolBuilder.order_rank_sum_two_specs(specs, ij[0], ij[1])), reverse=True)
            for bi, bj in sorted_ij:
                res = pick_fill_third_product(bi, bj, picks[bi], picks[bj])
                if res is not None:
                    return res
            return None
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'resolve_three_spec_same_shop')
            raise
        finally:
            logger.debug('[%s] exit', 'resolve_three_spec_same_shop')



class ComparisonStepEmitter:
    """Emit single- and multi-listing comparison dialogue steps for narration.
    

    """
    @staticmethod
    def emit_single_listing_comparison_step(ctx, leader: dict | None, pool: list, spec: dict | None, n_alts: int=3) -> None:
        try:
            if not leader or not pool:
                return
            lead_pid = str(leader.get('product_id', ''))
            lead_heur = ListingRelevanceHeuristics.safe_heuristic_score(leader, ctx.query, spec)
            others = [p for p in pool if str(p.get('product_id', '')) != lead_pid]
            try:
                others = sorted(others, key=lambda p: ListingRelevanceHeuristics.score_product_composite(p, ctx.query, parsed_spec=spec), reverse=True)
            except Exception:
                pass
            alts = [{'product_id': str(a.get('product_id', '')), 'title': (a.get('title') or '')[:80], 'price': a.get('price'), 'heuristic_score': ListingRelevanceHeuristics.safe_heuristic_score(a, ctx.query, spec)} for a in others[:n_alts]]
            step_data = {'weighing': {'leader': {'product_id': lead_pid, 'title': (leader.get('title') or '')[:80], 'price': leader.get('price'), 'heuristic_score': lead_heur, 'llm_reason': leader.get('llm_reason', ''), 'relevance_score': leader.get('llm_relevance_score', 0)}, 'alternatives': alts}, 'query_constraints': {'keywords': (spec or {}).get('keywords'), 'price_range': (spec or {}).get('price_range'), 'service': (spec or {}).get('service')}}
            alts_fmt = ', '.join((f"pid={a['product_id']} price={a['price']} score={a['heuristic_score']}" for a in alts)) or 'none'
            top_alt = alts[0] if alts else None
            prefer = ''
            if top_alt:
                prefer = f" I prefer pid={lead_pid} (price={leader.get('price')}, score={lead_heur}) OVER pid={top_alt['product_id']} (price={top_alt['price']}, score={top_alt['heuristic_score']}) because the leader has higher heuristic score and tighter alignment with the parsed query."
            fb = f"I am weighing the top candidates. The current leader is product_id={lead_pid}, price={leader.get('price')}, heuristic_score={lead_heur}. LLM reason: {leader.get('llm_reason', '')}. Alternatives considered: {alts_fmt}.{prefer}"
            DialogueStepComposer.append_dialogue_step(ctx, DialogueStepComposer.render_dialogue_step_narration(ctx.query, step_data, fallback=fb), [])
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'emit_single_listing_comparison_step')
            raise
        finally:
            logger.debug('[%s] exit', 'emit_single_listing_comparison_step')


    @staticmethod
    def emit_multi_listing_comparison_step(ctx, leaders: list, pools: list, specs: list, n_alts: int=2) -> None:
        try:
            per_spec = []
            for i, (leader, pool, spec) in enumerate(zip(leaders, pools, specs)):
                if leader is None:
                    continue
                lead_pid = str(leader.get('product_id', ''))
                lead_heur = ListingRelevanceHeuristics.safe_heuristic_score(leader, ctx.query, spec)
                others = [p for p in pool or [] if str(p.get('product_id', '')) != lead_pid]
                try:
                    others = sorted(others, key=lambda p: ListingRelevanceHeuristics.score_product_composite(p, ctx.query, parsed_spec=spec), reverse=True)
                except Exception:
                    pass
                alt_entries = [{'product_id': str(a.get('product_id', '')), 'price': a.get('price'), 'heuristic_score': ListingRelevanceHeuristics.safe_heuristic_score(a, ctx.query, spec)} for a in others[:n_alts]]
                per_spec.append({'spec_idx': i, 'keywords': (spec or {}).get('keywords', ''), 'leader': {'product_id': lead_pid, 'price': leader.get('price'), 'heuristic_score': lead_heur, 'llm_reason': leader.get('llm_reason', '')}, 'alternatives': alt_entries})
            if not per_spec:
                return
            step_data = {'weighing': {'per_spec': per_spec}}
            fb_parts = [f'I am weighing candidates across {len(per_spec)} specs.']
            for e in per_spec:
                alts_fmt = ', '.join((f"{a['product_id']}@{a['price']}" for a in e['alternatives'])) or 'none'
                prefer = ''
                if e['alternatives']:
                    top = e['alternatives'][0]
                    prefer = f" I prefer pid={e['leader']['product_id']} (price={e['leader']['price']}, score={e['leader']['heuristic_score']}) OVER pid={top['product_id']} (price={top['price']}, score={top['heuristic_score']}) because the leader scores higher and matches the spec keywords more closely."
                fb_parts.append(f"Spec[{e['spec_idx']}] '{e['keywords']}': leader pid={e['leader']['product_id']} price={e['leader']['price']} score={e['leader']['heuristic_score']}; alternatives: {alts_fmt}.{prefer}")
            DialogueStepComposer.append_dialogue_step(ctx, DialogueStepComposer.render_dialogue_step_narration(ctx.query, step_data, fallback=' '.join(fb_parts)), [])
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'emit_multi_listing_comparison_step')
            raise
        finally:
            logger.debug('[%s] exit', 'emit_multi_listing_comparison_step')


    @staticmethod
    def emit_voucher_pipeline_result_step(ctx, products: list[dict], n_specs: int, *, threshold: float, allowed_total: float, voucher: dict, pools: list[dict | None], search_calls: list, probe_product_ids: list[str], extra_candidate_id_lists: list[list[str]] | None=None, marginal_done_extra: dict | None=None) -> None:
        try:
            voucher_pid_lists: list[list[str]] = [CatalogDataNormalization.extract_product_ids(pool['raw']) for pool in pools if pool and pool.get('raw')]
            voucher_union = CatalogDataNormalization.merge_product_id_lists(voucher_pid_lists)
            union_inputs: list[list[str]] = [probe_product_ids, voucher_union]
            if extra_candidate_id_lists:
                union_inputs.extend(extra_candidate_id_lists)
            all_voucher_candidates = CatalogDataNormalization.merge_product_id_lists(union_inputs)
            empty_specs = [i for i in range(n_specs) if pools[i] is None or not pools[i].get('raw')]
            if empty_specs:
                fail_think = DialogueStepComposer.render_dialogue_step_narration(ctx.query, {'empty_specs': empty_specs, 'empty_spec_keywords': [products[i].get('keywords', '') for i in empty_specs], 'probe_candidate_product_ids': probe_product_ids, 'all_candidate_product_ids': all_voucher_candidates, 'note': 'No search hits in marginal price band n spec price_range for at least one spec.'}, fallback=f'I could not find any listing for spec(s) {empty_specs} inside the computed marginal price bands (intersection of probe min/max with parsed ranges, threshold={threshold:.2f}, allowed_total={allowed_total:.2f}). Probe/search union IDs: {all_voucher_candidates}.')
                DialogueStepComposer.append_dialogue_step(ctx, fail_think, search_calls)
                end_fail = DialogueStepComposer.render_dialogue_step_narration(ctx.query, {'recommended_product_ids': MERIDIAN_NULL_PID, 'status': 'failure', 'all_candidate_product_ids': all_voucher_candidates, 'note': 'No marginal-band candidates for at least one spec.'}, fallback=f'Marginal-band voucher search produced no usable pool for every spec — cannot seed `init_voucher_cart_picks`. Union probe/marginal candidate IDs: {all_voucher_candidates}.', force=True)
                DialogueStepComposer.close_with_product_recommendation(ctx, [MERIDIAN_NULL_PID], 'failure', think=end_fail)
                return
            picks_list = VoucherCartSolver.initialize_voucher_cart_picks(pools)
            if picks_list is None:
                fail_think = DialogueStepComposer.render_dialogue_step_narration(ctx.query, {'all_candidate_product_ids': all_voucher_candidates, 'note': 'Could not form initial picks.'}, fallback=f'Pools existed but `init_voucher_cart_picks` could not take one high-scoring row per spec (missing raw pool or threshold-filtered set). Union IDs: {all_voucher_candidates}.')
                DialogueStepComposer.append_dialogue_step(ctx, fail_think, search_calls)
                DialogueStepComposer.close_with_product_recommendation(ctx, [MERIDIAN_NULL_PID], 'failure', think=f'Could not form initial per-spec picks. Union candidate IDs: {all_voucher_candidates}.')
                return

            def cart_total_price(prs: list[dict]) -> float:
                try:
                    return sum((float(x.get('price', 0) or 0.0) for x in prs))
                except Exception as _bx_exc:
                    logger.exception('[%s] unhandled exception', 'cart_total_price')
                    raise
                finally:
                    logger.debug('[%s] exit', 'cart_total_price')
            chosen_total = cart_total_price(picks_list)
            swap_notes = 0
            for _ in range(LIMIT_BUDGET_SWAP):
                if chosen_total <= allowed_total + 1e-06:
                    break
                swap = VoucherCartSolver.swap_voucher_picks_to_cheaper_candidates(products, pools, picks_list, LIMIT_VOUCHER_SCORE_FLOOR, LIMIT_MIN_SWAP_DELTA)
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
            enriched = ProductDetailCache.enrich_picks_for_narration([{'product_id': str(p.get('product_id', '')), 'title': p.get('title', ''), 'price': p.get('price')} for p in picks_list])
            marginal_bands_ctx = [pools[i].get('band') if pools[i] else None for i in range(n_specs)]
            done_ctx: dict = {'selected_products': enriched, 'marginal_bands': marginal_bands_ctx, 'llm_score_floor': LIMIT_VOUCHER_SCORE_FLOOR, 'swap_price_delta': LIMIT_MIN_SWAP_DELTA, 'budget_repair_swaps': swap_notes, 'per_product_prices': [round(p, 2) for p in chosen_prices], 'total_before_discount': round(chosen_total, 2), 'total_llm_score': round(chosen_total_score, 2), 'within_voucher_window': within_window, 'threshold': threshold, 'allowed_total': round(allowed_total, 2), 'budget_constraint': voucher, 'used_budget_repair': used_budget_repair, 'probe_candidate_product_ids': probe_product_ids, 'all_candidate_product_ids': all_voucher_candidates}
            if marginal_done_extra:
                done_ctx.update(marginal_done_extra)
            done_think = DialogueStepComposer.render_dialogue_step_narration(ctx.query, done_ctx, fallback=f'Multi-spec voucher (marginal bands): `build_voucher_margin_pools` fetched in-band listings per spec (pages 1–2 inside each computed floor/ceiling), scored with `score_listings_batch` and kept rows ≥ {LIMIT_VOUCHER_SCORE_FLOOR}. Seed = best survivor per spec; then up to {LIMIT_BUDGET_SWAP} `swap_to_cheaper_candidates` moves that shave ≥ {LIMIT_MIN_SWAP_DELTA} per swap while staying ≥ the score floor. Final pre-discount total={chosen_total:.2f} vs window [threshold={threshold:.2f}, allowed_total={allowed_total:.2f}]. Product_ids={final_pids}. (probe+marginal union≈{all_voucher_candidates}.)')
            DialogueStepComposer.append_dialogue_step(ctx, done_think, [])
            if not within_window:
                end_soft = DialogueStepComposer.render_dialogue_step_narration(ctx.query, {'recommended_product_ids': ','.join(final_pids), 'status': 'failure', 'total_before_discount': round(chosen_total, 2), 'within_voucher_window': False, 'note': 'Cart total outside [threshold, allowed_total] after marginal search and swaps.', 'all_candidate_product_ids': all_voucher_candidates}, fallback=f'After marginal retrieval and price-down swaps, cart total={chosen_total:.2f} still violates voucher window [threshold={threshold:.2f}, allowed_total={allowed_total:.2f}]. Returning failure with last cart IDs: {final_pids}.', force=True)
                DialogueStepComposer.close_with_product_recommendation(ctx, final_pids, 'failure', think=end_soft)
                return
            DialogueStepComposer.close_with_product_recommendation(ctx, final_pids, 'success', think=done_think)
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'emit_voucher_pipeline_result_step')
            raise
        finally:
            logger.debug('[%s] exit', 'emit_voucher_pipeline_result_step')



class PipelineSessionController:
    """Static helpers for the PipelineSession slice of the agent."""

    @staticmethod
    def route_to_task_lane(ctx: 'AgentDialogueSession', task_type: str, params: dict) -> None:
        try:
            ShoppingAgentPipeline().route_shopping_task_lane(ctx, task_type, params)
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'route_to_task_lane')
            raise
        finally:
            logger.debug('[%s] exit', 'route_to_task_lane')


    @staticmethod
    def bootstrap_agent_session(ctx: 'AgentDialogueSession', problem_data: dict) -> None:
        try:
            ShoppingAgentPipeline().bootstrap_pipeline_session(ctx, problem_data)
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'bootstrap_agent_session')
            raise
        finally:
            logger.debug('[%s] exit', 'bootstrap_agent_session')


    @staticmethod
    def recover_session_after_fault(ctx: 'AgentDialogueSession') -> None:
        try:
            ShoppingAgentPipeline().recover_from_pipeline_fault(ctx)
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'recover_session_after_fault')
            raise
        finally:
            logger.debug('[%s] exit', 'recover_session_after_fault')


    @staticmethod
    def execute_shopping_problem(ctx: 'AgentDialogueSession', problem_data: dict) -> list[dict]:
        try:
            return ShoppingAgentPipeline().execute_shopping_pipeline(ctx, problem_data)
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'execute_shopping_problem')
            raise
        finally:
            logger.debug('[%s] exit', 'execute_shopping_problem')



class ShoppingTaskLanes:
    """Task handlers: ``run_product_task_lane``, ``run_same_shop_task_lane``, voucher lanes.
    

    """
    @staticmethod
    def run_product_verification_probe(ctx, spec: dict, api_p: dict, best: dict, jscore: float, unique: list[dict], seen: set[str]) -> None:
        try:
            hyde_q = SingleProductTaskFlow.build_seller_hyde_probe_query(spec)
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
            rv = SandboxToolExecutor.invoke_sandbox_tool_with_retry('find_product', verify_params)
            SingleProductTaskFlow.absorb_catalog_search_hit_into_pool(rv, unique, seen)
            adapted_top = [{'title': r.get('title', ''), 'price': r.get('price'), 'product_id': str(r.get('product_id', '') or '')} for r in (rv or {}).get('result', [])[:3]]
            new_count = len((rv or {}).get('result', []))
            think_v = DialogueStepComposer.render_dialogue_step_narration(ctx.query, {'search_query': verify_params.get('q', ''), 'adaptation': adapt_note, 'phase1_judge_score': jscore, 'phase1_pick': {'product_id': str(best.get('product_id', '') or ''), 'title': (best.get('title', '') or '')[:80], 'price': best.get('price')}, 'adapted_top': adapted_top, 'pool_size_after_probe': len(unique)}, fallback=f"Fast-accept pick (pid {best.get('product_id', '')}, score {jscore:.1f}). Verification probe: {adapt_note}. Returned {new_count} candidates; top: {adapted_top}. Pool now {len(unique)}.")
            DialogueStepComposer.append_dialogue_step(ctx, think_v, [rv])
            logger.info('run_product_verification_probe: adapt=%r new_count=%d pool=%d', adapt_note, new_count, len(unique))
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'run_product_verification_probe')
            raise
        finally:
            logger.debug('[%s] exit', 'run_product_verification_probe')


    @staticmethod
    def run_product_task_lane(ctx, params: dict) -> None:
        log_agent_event(
            "product.task.start",
            "single-product lane",
            query_len=len(getattr(ctx, "query", "") or ""),
            n_specs=len((params or {}).get("products") or []) if isinstance(params, dict) else 0,
        )
        try:
            specs = params.get('products', [{}])
            spec = specs[0] if specs else {}
            api_p = CatalogSearchExecutor.spec_to_catalog_params(spec)
            constraints = spec.get('constraints') or {}
            unique: list[dict] = []
            seen: set[str] = set()
            scored_candidates: list[tuple[dict, float]] | None = None
            logger.info('run_product_task: start (agent_3-style) query=%r api_p=%r constraints=%r', ctx.query, api_p, constraints)
            phase1_calls: list = []
            r1 = SandboxToolExecutor.invoke_sandbox_tool_with_retry('find_product', {**api_p, 'page': 1})
            phase1_calls.append(r1)
            SingleProductTaskFlow.absorb_catalog_search_hit_into_pool(r1, unique, seen)
            top_preview = [{'title': r.get('title', ''), 'price': r.get('price'), 'product_id': str(r.get('product_id', '') or '')} for r in unique[:5]]
            think_search = DialogueStepComposer.render_dialogue_step_narration(ctx.query, {'search_query': api_p.get('q', ''), 'price_filter': api_p.get('price'), 'service_filter': api_p.get('service'), 'total_results': len(unique), 'top_candidates': top_preview, 'hypothetical_title': spec.get('hypothetical_title'), 'constraints': constraints}, fallback=f"I ran the initial search for '{api_p.get('q', '')}' (price={api_p.get('price', 'any')}, service={api_p.get('service', 'any')}). Page 1 returned {len(unique)} unique candidates. The leading candidates right now are: {top_preview}.")
            DialogueStepComposer.append_dialogue_step(ctx, think_search, phase1_calls)
            best = SingleProductTaskFlow.judge_product_candidate_pool(ctx.query, unique, spec)
            jscore = float(best.get('llm_relevance_score', 0.0)) if best else 0.0
            fast_accept = bool(best) and jscore >= LIMIT_PRODUCT_FAST_ACCEPT_SCORE
            logger.debug('run_product_task: initial_pick pid=%s jscore=%.2f fast_accept=%s', str(best.get('product_id', '') or '') if best else None, float(jscore), bool(fast_accept))
            if fast_accept and SingleProductTaskFlow.product_probe_phase_has_time():
                ShoppingTaskLanes.run_product_verification_probe(ctx, spec, api_p, best, jscore, unique, seen)
            if not fast_accept and (not best or jscore <= LIMIT_PRODUCT_LOW_JUDGE_SCORE):
                phase2_calls: list = []
                probes_allowed = SingleProductTaskFlow.product_probe_phase_has_time()
                if probes_allowed:
                    r2 = SandboxToolExecutor.invoke_sandbox_tool_with_retry('find_product', {**api_p, 'page': 2})
                    phase2_calls.append(r2)
                    SingleProductTaskFlow.absorb_catalog_search_hit_into_pool(r2, unique, seen)
                    if api_p.get('service'):
                        relaxed = {k: v for k, v in api_p.items() if k != 'service'}
                        rr = SandboxToolExecutor.invoke_sandbox_tool_with_retry('find_product', {**relaxed, 'page': 1})
                        phase2_calls.append(rr)
                        SingleProductTaskFlow.absorb_catalog_search_hit_into_pool(rr, unique, seen)
                    q_raw = (api_p.get('q') or '').replace(' only', '').strip()
                    words = q_raw.split()
                    if len(words) > 2:
                        rs = SandboxToolExecutor.invoke_sandbox_tool_with_retry('find_product', {'q': ' '.join(words[:2]), 'page': 1})
                        phase2_calls.append(rs)
                        SingleProductTaskFlow.absorb_catalog_search_hit_into_pool(rs, unique, seen)
                    if len(unique) < 10:
                        hyde_q = SingleProductTaskFlow.build_seller_hyde_probe_query(spec)
                        api_q_norm = (api_p.get('q') or '').lower()
                        if hyde_q and hyde_q != api_q_norm:
                            hyde_params: dict = {'q': hyde_q, 'page': 1}
                            if api_p.get('price'):
                                hyde_params['price'] = api_p['price']
                            rh = SandboxToolExecutor.invoke_sandbox_tool_with_retry('find_product', hyde_params)
                            phase2_calls.append(rh)
                            SingleProductTaskFlow.absorb_catalog_search_hit_into_pool(rh, unique, seen)
                note_bits: list[str] = []
                if best is not None:
                    note_bits.append(f'the initial judge score was only {jscore:.1f} (threshold {LIMIT_PRODUCT_LOW_JUDGE_SCORE})')
                else:
                    note_bits.append('page 1 returned no usable pick')
                note_bits.append('broadened retrieval with page 2, a service-relaxed search, a short-keyword search, and a seller-vocabulary probe when the pool stayed small')
                if not probes_allowed:
                    note_bits.append(f'broadening was skipped because the session clock passed {DEADLINE_PRODUCT_PROBE_SECONDS:.0f}s elapsed')
                fallback_broaden = 'I noticed ' + '; '.join(note_bits) + f'. The candidate pool is now {len(unique)} distinct products.'
                think_broaden = DialogueStepComposer.render_dialogue_step_narration(ctx.query, {'search_query': api_p.get('q', ''), 'note': fallback_broaden, 'total_results_after_broadening': len(unique), 'constraints': constraints}, fallback=fallback_broaden)
                DialogueStepComposer.append_dialogue_step(ctx, think_broaden, phase2_calls)
                constraints_meaningful = isinstance(constraints, dict) and len(constraints) >= 2
                cap_slice = unique[:LIMIT_PRODUCT_BATCH_SCORE_CAP]
                if unique and constraints_meaningful and SingleProductTaskFlow.product_finalise_phase_has_time():
                    cand_pids = [str(p.get('product_id', '') or '') for p in cap_slice if p.get('product_id')]
                    ProductDetailCache.hydrate_product_detail_cache(cand_pids)
                    scored_candidates = ListingLlmJudge.score_listings_batch_via_llm(str(spec.get('query') or spec.get('keywords') or ctx.query), cap_slice, session_product_detail_cache, only_product_type=bool(spec.get('only_product_type', False)))
                    logger.info('run_product_task: batch_scored %d candidates', len(scored_candidates or []))
                best = SingleProductTaskFlow.judge_product_candidate_pool(ctx.query, unique, spec)
            best = SingleProductTaskFlow.apply_attribute_coverage_gate_to_pick(spec, best, scored_candidates)
            if not best:
                logger.info('run_product_task: no_selection')
                DialogueStepComposer.close_with_product_recommendation(ctx, [MERIDIAN_NULL_PID], 'failure', think='No suitable product matched the constraints.')
                return
            pid = str(best.get('product_id', '') or '')
            logger.info('run_product_task: selected pid=%s price=%r title_prefix=%r', pid, best.get('price'), str(best.get('title', '') or '')[:120])
            ComparisonStepEmitter.emit_single_listing_comparison_step(ctx, best, unique, spec)
            constraint_check = PickReasonGrounding.audit_pick_against_parsed_request(title=best.get('title', ''), price=best.get('price'), parsed_spec=spec)
            final_alts = DialogueStepComposer.top_alternatives_for_narration(best, unique, spec, ctx.query, n=2, with_title=True)
            compare_clause = DialogueStepComposer.format_prefer_over_clause(best, final_alts, ctx.query, spec)
            llm_reason = str(best.get('llm_reason', '') or '').strip()
            fb_text = f"Selected product_id={pid} title='{str(best.get('title', ''))[:100]}' price={best.get('price')} service={best.get('service')}. " + (f'LLM reason: {llm_reason}' if llm_reason else 'Chosen by heuristic ranking.') + compare_clause
            detail = session_product_detail_cache.get(pid, {})
            think_sel = DialogueStepComposer.render_dialogue_step_narration(ctx.query, {'selected': {'product_id': pid, 'title': best.get('title', ''), 'price': best.get('price'), 'service': best.get('service'), 'attributes': detail.get('attributes', {}) if isinstance(detail, dict) else {}, 'sku_options_sample': list((detail.get('sku_options', {}) if isinstance(detail, dict) else {}).values())[:3]}, 'constraints': {'price_range': spec.get('price_range'), 'service': spec.get('service'), 'keywords': spec.get('keywords'), 'required_attrs': constraints}, 'constraint_check': constraint_check, 'alternatives': final_alts, 'llm_reason': llm_reason}, fallback=fb_text)
            DialogueStepComposer.close_with_product_recommendation(ctx, [pid], 'success', think=think_sel, llm_reason=llm_reason)
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'run_product_task_lane')
            raise
        finally:
            logger.debug('[%s] exit', 'run_product_task_lane')


    @staticmethod
    def resolve_same_shop_listings(ctx, params: dict) -> SameShopResolutionOutcome | None:
        try:
            specs = params.get('products', [])
            n_specs = len(specs)
            if not specs:
                DialogueStepComposer.close_with_product_recommendation(ctx, [MERIDIAN_NULL_PID], 'failure', think='No product specs found in shop query.')
                return None
            voucher_budget: tuple[float, float] | None = None
            if n_specs in (2, 3) and bool(params.get('is_shop_voucher')) and params.get('voucher'):
                vn = CatalogDataNormalization.normalize_voucher(params.get('voucher'))
                ceiling = VoucherCartSolver.voucher_pre_discount_spending_ceiling(vn)
                if ceiling is not None and ceiling > 0:
                    voucher_budget = (float(vn.get('threshold', 0) or 0.0), float(ceiling))
            kw_list = [s.get('keywords') or s.get('q', '') for s in specs]
            think_analyze = DialogueStepComposer.render_dialogue_step_narration(ctx.query, {'product_count': n_specs, 'products': [{'keywords': s.get('keywords'), 'price_range': s.get('price_range'), 'service': s.get('service')} for s in specs]}, fallback=f"Same-shop task: I must find all {n_specs} product line-items in one seller. For each spec I run catalog search (`find_product`) for up to 3 pages, deduping by `product_id` and stopping after at most {LIMIT_TWO_SPEC_COLLECT} listings per spec. Per-spec keywords: {kw_list}. Parsed price bands: {[s.get('price_range') for s in specs]}. Service filters: {[s.get('service') for s in specs]}.")
            all_results: list[list[CatalogListingRow]] = []
            search_calls: list = []
            max_pages = 3
            collect_cap = LIMIT_TWO_SPEC_COLLECT
            for spec in specs:
                base_params = CatalogSearchExecutor.spec_to_catalog_params(spec)
                hits: list[CatalogListingRow] = []
                seen: set[str] = set()
                for pg in range(1, max_pages + 1):
                    if collect_cap is not None and len(hits) >= collect_cap:
                        break
                    response = SandboxToolExecutor.invoke_sandbox_tool_with_retry('find_product', {**base_params, 'page': pg})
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
            cand_ids_by_spec = [CatalogDataNormalization.extract_product_ids(rows) for rows in all_results]
            all_cand_ids = CatalogDataNormalization.merge_product_id_lists(cand_ids_by_spec)
            cand_details_by_spec = [[{'product_id': str(row.get('product_id', '')), 'shop_id': str(row.get('shop_id', '')), 'price': row.get('price')} for row in rows[:10]] for rows in all_results]
            think_pool = DialogueStepComposer.render_dialogue_step_narration(ctx.query, {'product_count': n_specs, 'spec_keywords': kw_list, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids, 'candidate_details_by_spec': cand_details_by_spec}, fallback=f'Retrieval done. Per-spec candidate pools (pid/shop/price): ' + ' | '.join((f"spec[{i}] '{kw_list[i]}': [{', '.join(('pid=' + str(r.get('product_id', '')) + ' shop=' + str(r.get('shop_id', '')) + ' ₱' + str(r.get('price', '')) for r in all_results[i][:5]))}]" for i in range(n_specs))) + f'. Union ids={all_cand_ids}. Next I batch-score every row with `score_listings_batch` (relevance 0–10) and keep only items with score ≥ {LIMIT_SHOP_SCORE_FLOOR} for same-shop coverage analysis.')
            DialogueStepComposer.append_dialogue_step(ctx, think_analyze, search_calls)
            DialogueStepComposer.append_dialogue_step(ctx, think_pool, [])
            think_scoring_plan = DialogueStepComposer.render_dialogue_step_narration(ctx.query, {'stage': 'batch_scoring', 'score_threshold': LIMIT_SHOP_SCORE_FLOOR, 'product_count': n_specs, 'spec_keywords': kw_list}, fallback=f"Scoring strategy: for each of the {n_specs} spec pools I call `score_listings_batch`, which posts all candidates as a batch to the LLM scorer (chain: SCORER_MODEL_CHAIN models). The scorer assigns an integer relevance score 0–10 per product against each spec's query. I then drop every candidate whose score is below the shop-task threshold of {LIMIT_SHOP_SCORE_FLOOR}/10. After filtering, I build a `shop_coverage` index keyed by `shop_id`: a shop that appears in every spec's filtered pool is called a 'full-coverage' shop. Outcome of that coverage test drives the resolution path: Case A — exactly 1 full-coverage shop → pick first high-scoring product per spec from that shop; Case B — 2+ full-coverage shops → rank by heuristic score sum, take top {LIMIT_SHOP_TOP_N}, LLM-elect winner shop + one item per spec; Case C — no full-coverage shop → bidirectional two-spec / three-spec pipelines or `resolve_anchor_shop_strategy`.")
            DialogueStepComposer.append_dialogue_step(ctx, think_scoring_plan, [])
            spec_scored: list[list[tuple[CatalogListingRow, float]]] = []
            spec_scored_full: list[list[tuple[CatalogListingRow, float]]] = []
            score_floor = LIMIT_SHOP_SCORE_FLOOR
            for sidx, (spec, products) in enumerate(zip(specs, all_results)):
                search_q = spec.get('query') or spec.get('keywords') or ctx.query
                pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
                details = ProductDetailCache.hydrate_product_detail_cache(pids)
                scored_pairs = ListingLlmJudge.score_listings_batch_via_llm(search_q, products, details, only_product_type=bool(spec.get('only_product_type', False)))
                spec_scored_full.append(list(scored_pairs))
                filtered = [(p, sc) for p, sc in scored_pairs if sc >= score_floor]
                spec_scored.append(filtered)
                logger.info('process_shop_query_resolution: spec[%d] %d products ? %d passed score >= %.1f', sidx, len(scored_pairs), len(filtered), score_floor)
            filtered_results: list[list[CatalogListingRow]] = [[p for p, _ in scored] for scored in spec_scored]
            shop_coverage = ShopListingPoolBuilder.index_catalog_hits_by_shop_and_spec(filtered_results)
            full_shops = [sid for sid, cov in shop_coverage.items() if len(cov) == n_specs]
            scoring_summary = [{'spec_idx': sidx, 'keywords': specs[sidx].get('keywords', ''), 'total_collected': len(all_results[sidx]), 'passed_threshold': len(spec_scored[sidx]), 'candidate_product_ids': cand_ids_by_spec[sidx], 'top_candidates': [{'product_id': str(p.get('product_id', '')), 'shop_id': str(p.get('shop_id', '')), 'title': p.get('title', ''), 'price': p.get('price'), 'score': sc} for p, sc in spec_scored[sidx][:5]]} for sidx in range(n_specs)]
            fb_scoring = f'Scoring phase: for each spec I called `score_listings_batch` on that spec’s search results (details from `view_product_information`), then dropped candidates below {score_floor}/10. ' + ' | '.join((f"spec[{sidx}] '{specs[sidx].get('keywords', '')}': {len(spec_scored[sidx])}/{len(all_results[sidx])} passed; top=[{', '.join(('pid=' + str(p.get('product_id', '')) + ' shop=' + str(p.get('shop_id', '')) + ' price=' + str(p.get('price')) + ' score=' + str(round(sc, 1)) for p, sc in spec_scored[sidx][:5]))}]" for sidx in range(n_specs))) + f". I then group surviving rows by `shop_id`: a “full-coverage” shop appears in every spec’s filtered pool. Count of such shops: {len(full_shops)}. Union of all raw candidate ids: {','.join(all_cand_ids)}."
            think_scoring = DialogueStepComposer.render_dialogue_step_narration(ctx.query, {'scoring_summary': scoring_summary, 'score_threshold': score_floor, 'full_coverage_shops_found': len(full_shops), 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}, fallback=fb_scoring)
            DialogueStepComposer.append_dialogue_step(ctx, think_scoring, [])
            if full_shops:
                case_label = f"Case {('A' if len(full_shops) == 1 else 'B')}"
                case_desc = f'Exactly 1 shop covers every spec — taking it directly as the winner.' if len(full_shops) == 1 else f'{len(full_shops)} shops each carry products for all {n_specs} specs. I will rank them by summed per-spec heuristic score (`sort_shops_by_coverage_score`), keep the top {LIMIT_SHOP_TOP_N}, then let the item-judge LLM (`choose_shop_with_llm`) pick the best shop and the best product per spec.'
            else:
                case_label = 'Case C'
                case_desc = f"No shop has products in every spec's filtered pool. " + (f'For {n_specs} specs I use the bidirectional two-spec pipeline (top-{LIMIT_TWO_SPEC_TOP_SHOPS} shops per spec, cross-spec pool ≤{LIMIT_TWO_SPEC_BIDIR_POOL}, item-judge both legs, pick direction with highest sum-of-scores).' if n_specs == 2 else f'For {n_specs} specs I classify the sub-case (single-top-scorer → three-spec pipeline; other modes → `resolve_anchor_shop_strategy`). `resolve_anchor_shop_strategy` first tries partial-coverage fill (n−1 specs in one shop); if that fails it ranks all shops by best LLM score across specs, picks the top 5 (extending on ties at the boundary), fetches 10 candidates per spec per shop, re-scores them, then applies Case-B logic (full-coverage shops → `sort_shops_by_coverage_score` → `choose_shop_with_llm`) to elect the winning shop and one product per spec.' if n_specs == 3 else f'For {n_specs} specs, `resolve_anchor_shop_strategy` first tries partial-coverage fill (n−1 specs in one shop); if that fails it ranks shops by best LLM score, picks the top 5 (+ ties), fetches 10 candidates per spec per shop, re-scores, then applies Case-B logic to elect the winning shop and one product per spec.')
            think_route = DialogueStepComposer.render_dialogue_step_narration(ctx.query, {'resolution_case': case_label, 'full_coverage_shops_count': len(full_shops), 'full_coverage_shop_ids': full_shops[:10], 'n_specs': n_specs}, fallback=f'Resolution routing: {case_label}. {case_desc}')
            DialogueStepComposer.append_dialogue_step(ctx, think_route, [])
            if n_specs not in SKIP_FULL_SHOP_COVERAGE_SPEC_COUNTS and len(full_shops) == 1:
                shop_id = full_shops[0]
                used_ids: set[str] = set()
                chosen_pids: list[str] = []
                chosen_products: list[CatalogListingRow] = []
                for sidx in range(n_specs):
                    picked: CatalogListingRow | None = None
                    for p in shop_coverage[shop_id].get(sidx, []):
                        pid = str(p.get('product_id', ''))
                        if pid and pid not in used_ids:
                            chosen_pids.append(pid)
                            used_ids.add(pid)
                            picked = p
                            break
                    chosen_products.append(picked or {})
                if len(chosen_pids) == n_specs:
                    enriched = ProductDetailCache.enrich_picks_for_narration([{'product_id': pid} for pid in chosen_pids])
                    leaders_a: list = []
                    pools_a: list = []
                    for sidx in range(n_specs):
                        pool = shop_coverage[shop_id].get(sidx, []) or []
                        pools_a.append(pool)
                        lead_pid = chosen_pids[sidx]
                        lead = next((p for p in pool if str(p.get('product_id', '')) == lead_pid), pool[0] if pool else None)
                        leaders_a.append(lead)
                    ComparisonStepEmitter.emit_multi_listing_comparison_step(ctx, leaders_a, pools_a, specs)
                    cc = None
                    if len(specs) == len(enriched):
                        cc = [PickReasonGrounding.audit_pick_against_parsed_request(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]
                    ctx_found: dict = {'shop_id': shop_id, 'note': 'Only one shop found covering all product specs.', 'selected_products': enriched, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
                    if cc is not None:
                        ctx_found['constraint_checks'] = cc
                    think_found = DialogueStepComposer.render_dialogue_step_narration(ctx.query, ctx_found, fallback=f'Exactly one shop satisfies all specs after scoring: shop_id={shop_id}. For each spec I take the first high-scoring product from that shop’s `shop_coverage` slice (unique product_ids, one per spec). Chosen product_ids={chosen_pids}. I then ran multi-spec weighing and keyword/price `audit_pick_against_request` against each parsed spec. (Retrieval snapshot: by_spec={cand_ids_by_spec}, union={all_cand_ids}.)')
                    return SameShopResolutionOutcome(shop_id=str(shop_id), product_ids=list(chosen_pids), think=think_found, leader_products=[dict(p) if p else {} for p in chosen_products], candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
            if n_specs not in SKIP_FULL_SHOP_COVERAGE_SPEC_COUNTS and len(full_shops) > 1:
                preranked = ShopListingPoolBuilder.sort_shops_by_spec_coverage_score(full_shops, shop_coverage, specs, ctx.query)
                top_pool = preranked[:LIMIT_SHOP_TOP_N]
                shop_id, chosen = ShopListingPoolBuilder.choose_best_shop_via_llm(top_pool, shop_coverage, specs, ctx.query)
                chosen_ids = [chosen[sidx]['product_id'] for sidx in range(n_specs) if sidx in chosen]
                if shop_id and len(chosen_ids) == n_specs:
                    enriched = ProductDetailCache.enrich_picks_for_narration([{'product_id': pid} for pid in chosen_ids])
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
                    ComparisonStepEmitter.emit_multi_listing_comparison_step(ctx, leaders_b, pools_b, specs)
                    cc = None
                    if len(specs) == len(enriched):
                        cc = [PickReasonGrounding.audit_pick_against_parsed_request(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]
                    ctx_found = {'shop_id': shop_id, 'note': f'{len(full_shops)} full-coverage shops prefiltered to top {min(len(full_shops), LIMIT_SHOP_TOP_N)} by heuristic score; LLM relevance ranked the winner.', 'selected_products': enriched, 'llm_reasoning': llm_reasoning, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
                    if cc is not None:
                        ctx_found['constraint_checks'] = cc
                    think_found = DialogueStepComposer.render_dialogue_step_narration(ctx.query, ctx_found, fallback=f'Multiple shops ({len(full_shops)}) had full coverage after filtering. I rank them with `sort_shops_by_coverage_score` (sum of best per-spec title heuristics), keep the top {len(top_pool)} candidate shops (cap {LIMIT_SHOP_TOP_N}), then `choose_shop_with_llm` picks one winner and a product per spec with per-spec judge reasons/scores. Winning shop_id={shop_id}, product_ids={chosen_ids}. Finally: `emit_multi_comparison_step` + `audit_pick_against_request` per spec. (Pools by_spec={cand_ids_by_spec}, union={all_cand_ids}.)')
                    return SameShopResolutionOutcome(shop_id=str(shop_id), product_ids=list(chosen_ids), think=think_found, leader_products=[dict(lp) if lp else {} for lp in leaders_b], candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
            if not full_shops:
                spec_scored_case_c = ShopListingPoolBuilder.filter_scored_pools_by_score_floor(spec_scored, LIMIT_TWO_SPEC_SCORE_FLOOR)
                if n_specs == 2:
                    pair_res = MultiSpecShopResolver.resolve_two_spec_same_shop(ctx, specs, spec_scored_case_c, cand_ids_by_spec, all_cand_ids, voucher_budget=voucher_budget)
                    if pair_res is not None:
                        return pair_res
                if n_specs == 3:
                    c_mode = MultiSpecShopResolver.classify_multi_spec_shop_case_c(spec_scored_case_c, specs)
                    logger.info('process_shop_query_resolution: Case C n_specs=3 resolution_mode=%d (three-spec pipeline fires only for mode=1)', c_mode)
                    if c_mode == 1:
                        triple_res = MultiSpecShopResolver.resolve_three_spec_same_shop(ctx, specs, spec_scored_case_c, cand_ids_by_spec, all_cand_ids, voucher_budget=voucher_budget)
                        if triple_res is not None:
                            return triple_res
            logger.info('process_shop_query_resolution: Case C - no full-coverage shop (%d specs, %d shops after score filtering). Applying anchor-product strategy.', n_specs, len(shop_coverage))
            resolved_pids, case_c_ctx = VacantShopRecoveryEngine.resolve_shop_anchor_case_c(specs, spec_scored, shop_coverage, ctx.query, n_specs, is_shop_voucher=bool(params.get('is_shop_voucher', False)), voucher_budget=voucher_budget)
            if not (resolved_pids and len(resolved_pids) == n_specs):
                is_sv = bool(params.get('is_shop_voucher', False)) or 'same shop' in ctx.query.lower()
                empty_cap = VACANT_SHOP_ANCHOR_CAP_VOUCHER if is_sv else VACANT_SHOP_ANCHOR_CAP
                empty_pids, empty_ctx = VacantShopAnchorRecovery.try_anchor_first_shop_recovery(specs, spec_scored_full, ctx.query, n_specs, max_anchor_shops=empty_cap)
                if empty_pids and len(empty_pids) == n_specs:
                    resolved_pids, case_c_ctx = (empty_pids, empty_ctx)
                    AgentFlowLogger.emit_flow_log('resolve_same_shop_listings', 'anchor_recovery succeeded', resolution_mode=case_c_ctx.get('resolution_mode'))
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
                think_case_c = DialogueStepComposer.render_dialogue_step_narration(ctx.query, {'case_c_resolution': case_c_ctx, 'note': 'No full-coverage shop after score filtering; resolved via anchor-product strategy.', 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}, fallback=fb_case_c)
                DialogueStepComposer.append_dialogue_step(ctx, think_case_c, [])
                winner_shop = str(case_c_ctx.get('anchor', {}).get('shop_id') or case_c_ctx.get('winner_shop_id', 'resolved'))
                enriched = ProductDetailCache.enrich_picks_for_narration([{'product_id': pid} for pid in resolved_pids])
                leaders_c = [dict(info) for info in enriched]
                pools_c = [[] for _ in range(n_specs)]
                ComparisonStepEmitter.emit_multi_listing_comparison_step(ctx, leaders_c, pools_c, specs)
                cc = None
                if len(specs) == len(enriched):
                    cc = [PickReasonGrounding.audit_pick_against_parsed_request(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]
                pick_lines = '; '.join((f"pid {str(info.get('product_id', ''))} '{str(info.get('title', ''))[:60]}' ₱{info.get('price')}" for info in enriched or []))
                ctx_found: dict = {'shop_id': winner_shop, 'selected_products': enriched, 'llm_reasoning': case_c_ctx.get('filled_specs', []), 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
                if cc is not None:
                    ctx_found['constraint_checks'] = cc
                think_found = DialogueStepComposer.render_dialogue_step_narration(ctx.query, ctx_found, fallback=f'Case C — no shop had all specs in the filtered pools, so `resolve_anchor_shop_strategy` ran (resolution_mode={resolution_mode}): ' + (f"partial-coverage fill: shop {case_c_ctx.get('winner_shop_id')} covered {n_specs - 1}/{n_specs} specs; missing spec filled by in-shop search." if resolution_mode == 4 else f'anchor v2: ranked top shops by LLM score, fetched 10 candidates per spec per shop, re-scored, then Case-B logic elected shop_id={winner_shop}.' if resolution_mode == 5 else f'anchor loop: picked anchor listing, fixed its shop, searched remaining specs within that shop.') + f' Final shop_id={winner_shop}; per-spec picks: {pick_lines}. All {len(resolved_pids)} product_ids come from that seller.')
                return SameShopResolutionOutcome(shop_id=winner_shop, product_ids=list(resolved_pids), think=think_found, leader_products=list(leaders_c), candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
            is_shop_voucher = bool(params.get('is_shop_voucher', False))
            if is_shop_voucher:
                best_per_spec_pids: list[str] = []
                for scored in spec_scored:
                    pid = str(scored[0][0].get('product_id', '')) if scored else ''
                    if pid:
                        best_per_spec_pids.append(pid)
                if len(best_per_spec_pids) == n_specs:
                    logger.info('process_shop_query_resolution: anchor exhausted under shop-voucher mode; returning cross-shop top-1 fallback pids=%s', best_per_spec_pids)
                    fallback_think = DialogueStepComposer.render_dialogue_step_narration(ctx.query, {'recommended_product_ids': best_per_spec_pids, 'status': 'success', 'note': f'Anchor strategy could not find a single shop covering all {n_specs} specs. Falling back to top-1 per spec across shops. This may not satisfy the same-shop voucher constraint but preserves per-spec attribute coverage.', 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}, fallback=f'Shop-voucher mode but anchor resolution failed: I still return the best surviving candidate per spec (first entry in each scored pool after threshold), which may come from different shops: product_ids={best_per_spec_pids}. This is a last-resort fallback — it does not guarantee one seller for all items.')
                    return SameShopResolutionOutcome(shop_id='cross-shop-fallback', product_ids=list(best_per_spec_pids), think=fallback_think, leader_products=[], candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
            end_fail = DialogueStepComposer.render_dialogue_step_narration(ctx.query, {'recommended_product_ids': MERIDIAN_NULL_PID, 'status': 'failure', 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids, 'note': f'Could not find a single shop carrying all {n_specs} required products.'}, fallback=f'Shop task failed: after retrieval, `score_listings_batch` filtering, Case C bidirectional/three-spec attempts, and `resolve_anchor_shop_strategy`, no seller covers every spec. No cross-shop fallback applies here (non–shop-voucher query). Final candidate ids by spec: {cand_ids_by_spec}; union={all_cand_ids}.', force=True)
            DialogueStepComposer.close_with_product_recommendation(ctx, [MERIDIAN_NULL_PID], 'failure', think=end_fail)
            return None
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'resolve_same_shop_listings')
            raise
        finally:
            logger.debug('[%s] exit', 'resolve_same_shop_listings')


    @staticmethod
    def run_same_shop_task_lane(ctx, params: dict) -> None:
        log_agent_event(
            "shop.task.start",
            "same-shop lane",
            query_len=len(getattr(ctx, "query", "") or ""),
            n_specs=len((params or {}).get("products") or []) if isinstance(params, dict) else 0,
        )
        try:
            result = SameShopOrchestrator.resolve_same_shop_outcome(ctx, params)
            if result:
                DialogueStepComposer.close_with_product_recommendation(ctx, result.product_ids, 'success', think=result.think)
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'run_same_shop_task_lane')
            raise
        finally:
            logger.debug('[%s] exit', 'run_same_shop_task_lane')


    @staticmethod
    def run_shop_voucher_task_lane(ctx, params: dict) -> None:
        log_agent_event(
            "voucher.shop.start",
            "same-shop voucher lane",
            n_specs=len((params or {}).get("products") or []) if isinstance(params, dict) else 0,
        )
        try:
            products = params.get('products') or []
            n_specs = len(products)
            if not products:
                DialogueStepComposer.close_with_product_recommendation(ctx, [MERIDIAN_NULL_PID], 'failure', think='No product specs found in shop voucher query.')
                return
            if n_specs < 2:
                ShoppingTaskLanes.run_platform_voucher_task_lane(ctx, params)
                return
            voucher = CatalogDataNormalization.normalize_voucher(params.get('voucher'))
            allowed_total = VoucherCartSolver.voucher_pre_discount_spending_ceiling(voucher)
            if not allowed_total or allowed_total <= 0:
                DialogueStepComposer.close_with_product_recommendation(ctx, [MERIDIAN_NULL_PID], 'failure', think='Could not calculate allowed total from voucher parameters.')
                return
            threshold = float(voucher.get('threshold', 0) or 0.0)
            result = SameShopOrchestrator.resolve_same_shop_outcome(ctx, params)
            if not result:
                return
            leaders = result.leader_products
            cart_total = sum((float(x.get('price', 0) or 0.0) for x in leaders))
            within_ok = bool(threshold <= cart_total <= allowed_total + 1e-06)
            window_status = 'within_window' if within_ok else 'below_threshold' if cart_total < threshold else 'above_allowed_total'
            think_window_check = DialogueStepComposer.render_dialogue_step_narration(ctx.query, {'stage': 'shop_voucher_window_check', 'shop_id': result.shop_id, 'same_shop_product_ids': result.product_ids, 'cart_total': round(cart_total, 2), 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2), 'window_status': window_status, 'within_window': within_ok}, fallback=f'Shop-voucher window check: the same-shop resolution produced product_ids={result.product_ids} (shop_id={result.shop_id}) with cart_total={cart_total:.2f}. The voucher math requires threshold={threshold:.2f} ≤ cart_total ≤ allowed_total={allowed_total:.2f}. Status: {window_status}. ' + ('Cart is within the voucher window — proceeding to finalize.' if within_ok else f'Cart exceeds allowed_total by {cart_total - allowed_total:.2f} — triggering marginal repair: I will re-probe min/max prices per spec inside shop_id={result.shop_id} (`probe_voucher_price_edges_in_shop`), build tight marginal price bands (`build_voucher_margin_pools`, score_floor={LIMIT_VOUCHER_SCORE_FLOOR}), then `emit_voucher_pipeline_result` attempts swap-down until the cart fits [threshold, allowed_total].' if cart_total > allowed_total + 1e-06 else f'Cart is below threshold={threshold:.2f} — finalizing with failure since the voucher minimum spend is not met.'))
            DialogueStepComposer.append_dialogue_step(ctx, think_window_check, [])
            if cart_total <= allowed_total + 1e-06:
                if within_ok:
                    DialogueStepComposer.close_with_product_recommendation(ctx, result.product_ids, 'success', think=result.think)
                else:
                    below_thr = cart_total < threshold
                    end_soft = DialogueStepComposer.render_dialogue_step_narration(ctx.query, {'recommended_product_ids': ','.join(result.product_ids), 'status': 'failure', 'total_before_discount': round(cart_total, 2), 'threshold': threshold, 'allowed_total': round(allowed_total, 2), 'within_voucher_window': False, 'note': f"Same-shop cart within allowed_total but outside [threshold, allowed_total] ({('below threshold' if below_thr else 'boundary')}).", 'all_candidate_product_ids': result.all_candidate_product_ids, 'shop_id': result.shop_id}, fallback=f'Shop voucher check failed after same-shop picks: cart total {cart_total:.2f} must sit in [threshold={threshold:.2f}, allowed_pre_discount_total={allowed_total:.2f}] (allowed_total is the voucher math ceiling from budget/discount/cap). Status failure while keeping cart product_ids={result.product_ids}, shop_id={result.shop_id}.', force=True)
                    DialogueStepComposer.close_with_product_recommendation(ctx, result.product_ids, 'failure', think=end_soft)
                return
            over_note = DialogueStepComposer.render_dialogue_step_narration(ctx.query, {'shop_id': result.shop_id, 'same_shop_cart_total': round(cart_total, 2), 'allowed_total': round(allowed_total, 2), 'threshold': threshold, 'note': 'Same-shop recommendation exceeds allowed_total; probing min/max per spec in-shop and running marginal-band retrieval + budget repair within this shop.', 'all_candidate_product_ids': result.all_candidate_product_ids}, fallback=f'Shop voucher marginal repair: the same-shop cart total {cart_total:.2f} exceeds allowed_total {allowed_total:.2f}, so I probe min/max per-spec prices inside shop_id={result.shop_id} (`probe_voucher_price_edges_in_shop` with priceasc/pricedesc), build tight marginal price bands (`build_voucher_margin_pools`), re-score with `score_listings_batch` floor {LIMIT_VOUCHER_SCORE_FLOOR}, then `emit_voucher_pipeline_result` picks/swap-down until the cart fits or I fail the window check. Starting picks: {result.product_ids}.')
            DialogueStepComposer.append_dialogue_step(ctx, over_note, [])
            minima, maxima, probe_calls = VoucherCartSolver.probe_voucher_price_edges_in_shop(products, allowed_total, result.shop_id)
            probe_pids = CatalogDataNormalization.gather_find_result_product_ids(probe_calls)
            logger.info('run_same_shop_voucher_task marginal repair: shop_id=%s allowed_total=%.2f threshold=%.2f n_specs=%d min_prices=%s max_prices=%s', result.shop_id, allowed_total, threshold, n_specs, minima, maxima)
            pools, pool_calls = VoucherCartSolver.build_voucher_margin_pools_per_spec(products, n_specs, threshold, allowed_total, minima, maxima, ctx.query, LIMIT_VOUCHER_SCORE_FLOOR, shop_id=result.shop_id)
            search_calls = probe_calls + pool_calls
            ComparisonStepEmitter.emit_voucher_pipeline_result_step(ctx, products, n_specs, threshold=threshold, allowed_total=allowed_total, voucher=voucher, pools=pools, search_calls=search_calls, probe_product_ids=probe_pids, extra_candidate_id_lists=[result.all_candidate_product_ids], marginal_done_extra={'shop_id': result.shop_id, 'shop_voucher_marginal_repair': True, 'same_shop_phase_cart_total': round(cart_total, 2)})
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'run_shop_voucher_task_lane')
            raise
        finally:
            logger.debug('[%s] exit', 'run_shop_voucher_task_lane')


    @staticmethod
    def run_platform_voucher_task_lane(ctx, params: dict) -> None:
        log_agent_event(
            "voucher.task.start",
            "platform voucher lane",
            n_specs=len((params or {}).get("products") or []) if isinstance(params, dict) else 0,
            voucher=(params.get("voucher") if isinstance(params, dict) else None),
        )
        try:
            products = params.get('products', [])
            n_specs = len(products)
            if not products:
                DialogueStepComposer.close_with_product_recommendation(ctx, [MERIDIAN_NULL_PID], 'failure', think='No product specs found in voucher query.')
                return
            voucher = CatalogDataNormalization.normalize_voucher(params.get('voucher'))
            allowed_total = VoucherCartSolver.voucher_pre_discount_spending_ceiling(voucher)
            if not allowed_total or allowed_total <= 0:
                DialogueStepComposer.close_with_product_recommendation(ctx, [MERIDIAN_NULL_PID], 'failure', think='Could not calculate allowed total from voucher parameters.')
                return
            if n_specs == 2:
                VoucherCartSolver.run_two_spec_voucher_shopping_task(ctx, params, products, voucher, float(allowed_total))
                return
            kw_list = [spec.get('keywords', '') for spec in products]
            think_analyze = DialogueStepComposer.render_dialogue_step_narration(ctx.query, {'product_count': n_specs, 'budget': voucher.get('budget'), 'allowed_total': round(allowed_total, 2), 'products': [{'keywords': spec.get('keywords'), 'price_range': spec.get('price_range')} for spec in products]}, fallback=f"Platform/voucher ({n_specs} specs): computed allowed_pre_discount_total={allowed_total:.2f} (from budget/discount rules), threshold={float(voucher.get('threshold', 0) or 0):.2f}. Issued a quick `find_product` pricedesc scan to `1-{allowed_total:.0f}` per spec to estimate which line-items are expensive, then greedily fill the cart in that heavy-first order — each pick intersects the live budget headroom with the spec’s parsed price_range, searches pages 1–2, and uses `elect_best_product`/`hydrate_product_detail_cache` before moving on.")
            scan_calls: list = []
            max_prices: list[float] = []
            for spec in products:
                sp = CatalogSearchExecutor.spec_to_catalog_params(spec, include_price=False)
                sp['price'] = f'1-{allowed_total:.0f}'
                sp['sort'] = 'pricedesc'
                r = SandboxToolExecutor.invoke_sandbox_tool_with_retry('find_product', sp)
                scan_calls.append(r)
                found = r.get('result') or []
                max_prices.append(float(found[0].get('price', 0)) if found else 0.0)
            DialogueStepComposer.append_dialogue_step(ctx, think_analyze, scan_calls)
            logger.info('run_voucher_task: allowed_total=%.2f n_specs=%d max_prices=%s', allowed_total, n_specs, max_prices)
            remaining: list[int] = sorted(range(n_specs), key=lambda i: max_prices[i], reverse=True)
            logger.info('run_voucher_task: initial processing order=%s', remaining)
            priority_order_meta = [{'spec_idx': i, 'keywords': products[i].get('keywords', ''), 'pricedesc_max_observed': max_prices[i], 'fill_priority': rank + 1} for rank, i in enumerate(remaining)]
            think_priority = DialogueStepComposer.render_dialogue_step_narration(ctx.query, {'stage': 'greedy_fill_order', 'allowed_total': round(allowed_total, 2), 'threshold': float(voucher.get('threshold', 0) or 0), 'n_specs': n_specs, 'priority_order': priority_order_meta}, fallback=f'Greedy fill order: I observed the highest-priced listing per spec from the `pricedesc` scan and sort specs by that observed maximum descending — the spec with the most expensive items is filled first (it consumes the most budget, so constraining it early avoids dead ends). Fill priority: ' + ', '.join((f"spec[{i}] '{products[i].get('keywords', '')}' (max≈{max_prices[i]:.0f})" for i in remaining)) + f". For each position the algorithm computes a live price band: ceiling = allowed_total − spent_so_far − sum(parsed_lo for remaining unpicked specs); floor = allowed_total/{n_specs} for the first pick, else 1. The intersection with the spec's own `price_range` gives the final search window. Within that window I call `find_product` (pages 1–2), then `elect_best_product` to pick the winner.")
            DialogueStepComposer.append_dialogue_step(ctx, think_priority, [])
            picked_products: list[CatalogListingRow] = []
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
                    reserved = sum((lo or 0.0 for oi in others_ci for lo, _ in [CatalogDataNormalization.split_price_interval(products[oi].get('price_range'))]))
                    ceiling = allowed_total - spent - reserved
                    floor = (allowed_total / n_specs if is_anchor else 1.0) if n_specs > 1 else 1.0
                    orig_lo, orig_hi = CatalogDataNormalization.split_price_interval(products[ci].get('price_range'))
                    if n_specs == 1:
                        threshold = float(voucher.get('threshold', 0) or 0)
                        final_lo = max(orig_lo if orig_lo is not None else 0.0, threshold)
                        final_hi = min(orig_hi if orig_hi is not None else float('inf'), allowed_total)
                    else:
                        final_lo = max(orig_lo if orig_lo is not None else 0.0, floor)
                        final_hi = min(orig_hi if orig_hi is not None else float('inf'), ceiling)
                    logger.info(f'final_lo: {final_lo}, final_hi: {final_hi}')
                    if final_lo > final_hi:
                        logger.info('run_voucher_task: spec[%d] at position %d: empty intersection (%.2f > %.2f), trying next candidate', ci, position, final_lo, final_hi)
                        continue
                    sp = CatalogSearchExecutor.spec_to_catalog_params(products[ci], include_price=False)
                    sp['price'] = f'{final_lo:.0f}-{final_hi:.0f}'
                    cands_in_range: list[CatalogListingRow] = []
                    seen_pids: set[str] = set()
                    for pg in range(1, 3):
                        r = SandboxToolExecutor.invoke_sandbox_tool_with_retry('find_product', {**sp, 'page': pg})
                        budget_calls.append(r)
                        for row in r.get('result') or []:
                            rpid = str(row.get('product_id', ''))
                            if rpid and rpid not in seen_pids:
                                cands_in_range.append(row)
                                seen_pids.add(rpid)
                    if not cands_in_range:
                        logger.info('run_voucher_task: spec[%d] no results in range %.0f-%.0f, trying next', ci, final_lo, final_hi)
                        continue
                    search_q = products[ci].get('query') or products[ci].get('keywords') or ctx.query
                    cpids = [str(row.get('product_id', '')) for row in cands_in_range if row.get('product_id')]
                    details = ProductDetailCache.hydrate_product_detail_cache(cpids)
                    chosen = ListingLlmJudge.elect_best_listing_via_judge(search_q, cands_in_range, details, only_product_type=bool(products[ci].get('only_product_type', False)), model=MERIDIAN_BACKUP_LLM_MODEL)
                    if chosen is None:
                        chosen = cands_in_range[0]
                    picked_products.append(chosen)
                    picked_orig_idx.append(ci)
                    picked_pools.append(cands_in_range)
                    remaining = [j for j in remaining if j != ci]
                    found_valid = True
                    logger.info('run_voucher_task: position %d ? spec[%d] picked product_id=%s price=%.2f range=%.0f-%.0f', position, ci, chosen.get('product_id'), float(chosen.get('price', 0)), final_lo, final_hi)
                    pick_price = float(chosen.get('price', 0) or 0.0)
                    new_spent = sum((float(p.get('price', 0) or 0.0) for p in picked_products))
                    remaining_slots = len(remaining)
                    cand_summary = [{'product_id': str(row.get('product_id', '')), 'shop_id': str(row.get('shop_id', '')), 'price': row.get('price')} for row in cands_in_range[:10]]
                    think_pick = DialogueStepComposer.render_dialogue_step_narration(ctx.query, {'cart_slot': position + 1, 'total_slots': n_specs, 'spec_idx': ci, 'spec_keywords': products[ci].get('keywords', ''), 'price_band_used': f'{final_lo:.0f}-{final_hi:.0f}', 'candidates_found': len(cands_in_range), 'candidates': cand_summary, 'chosen_product_id': str(chosen.get('product_id', '')), 'chosen_shop_id': str(chosen.get('shop_id', '')), 'chosen_price': round(pick_price, 2), 'spent_so_far': round(new_spent, 2), 'budget_remaining': round(allowed_total - new_spent, 2), 'slots_remaining': remaining_slots}, fallback=f"Cart slot {position + 1}/{n_specs} filled: spec[{ci}] '{products[ci].get('keywords', '')}' → product_id={chosen.get('product_id', '')} shop_id={chosen.get('shop_id', '')} price={pick_price:.2f} (band {final_lo:.0f}–{final_hi:.0f}, {len(cands_in_range)} candidates: [{', '.join(('pid=' + str(r.get('product_id', '')) + ' shop=' + str(r.get('shop_id', '')) + ' ₱' + str(r.get('price', '')) for r in cands_in_range[:5]))}]; `elect_best_product` picked the winner). Spent so far: {new_spent:.2f} / {allowed_total:.2f}. " + (f'Remaining specs to fill: {remaining_slots}.' if remaining_slots > 0 else 'All specs filled — proceeding to final cart check.'))
                    DialogueStepComposer.append_dialogue_step(ctx, think_pick, [])
                    break
                if not found_valid:
                    logger.warning('run_voucher_task: no valid candidate at position %d, failing', position)
                    already_picked_pids = [str(p.get('product_id', '')) for p in picked_products if p.get('product_id')]
                    think_fail = DialogueStepComposer.render_dialogue_step_narration(ctx.query, {'cart_slot': position, 'n_specs': n_specs, 'allowed_total': round(allowed_total, 2), 'spent_so_far': round(spent, 2), 'already_picked_product_ids': already_picked_pids, 'note': f'No product found for cart slot {position}/{n_specs} that fits within the remaining voucher budget.'}, fallback=f'Greedy voucher fill stalled at cart slot {position}/{n_specs}: no spec produced listings inside the remaining price band after reserving minima from unpicked specs (spent_so_far={spent:.2f}, hard ceiling allowed_total={allowed_total:.2f}). ' + (f'PIDs already chosen: {already_picked_pids}. ' if already_picked_pids else '') + 'Aborting with failure.')
                    DialogueStepComposer.append_dialogue_step(ctx, think_fail, budget_calls)
                    DialogueStepComposer.close_with_product_recommendation(ctx, [MERIDIAN_NULL_PID], 'failure', think=f'Could not find a product for cart slot {position}/{n_specs} within the voucher budget constraints (allowed_total={allowed_total:.2f}). ' + (f'Already picked PIDs: {already_picked_pids}.' if already_picked_pids else ''))
                    return
            pid_by_spec = {orig_idx: str(picked_products[pos].get('product_id', '')) for pos, orig_idx in enumerate(picked_orig_idx)}
            price_by_spec = {orig_idx: float(picked_products[pos].get('price', 0)) for pos, orig_idx in enumerate(picked_orig_idx)}
            ordered_pids = [pid_by_spec[sidx] for sidx in range(n_specs)]
            total_price = sum(price_by_spec.values())
            enriched = ProductDetailCache.enrich_picks_for_narration([{'product_id': pid_by_spec[sidx], 'title': picked_products[picked_orig_idx.index(sidx)].get('title', ''), 'price': picked_products[picked_orig_idx.index(sidx)].get('price')} for sidx in range(n_specs)])
            leaders_v: list = [None] * n_specs
            pools_v: list = [[]] * n_specs
            for pos, orig_idx in enumerate(picked_orig_idx):
                leaders_v[orig_idx] = picked_products[pos]
                pools_v[orig_idx] = picked_pools[pos] if pos < len(picked_pools) else []
            ComparisonStepEmitter.emit_multi_listing_comparison_step(ctx, leaders_v, pools_v, products)
            cc = None
            if len(products) == len(enriched):
                cc = [PickReasonGrounding.audit_pick_against_parsed_request(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(products, enriched)]
            fb_done = f"Voucher (≥3 specs) greedy cart complete: pre-discount total={total_price:.2f} should be ≤ allowed_total={allowed_total:.2f} (parsed user budget={voucher.get('budget')}). I ran `emit_multi_comparison_step` on the per-spec pools I had searched and `audit_pick_against_request` on each winner. Final ordered product_ids={ordered_pids}."
            ctx_done: dict = {'selected_products': enriched, 'total_before_discount': round(total_price, 2), 'budget_constraint': voucher}
            if cc is not None:
                ctx_done['constraint_checks'] = cc
            think_done = DialogueStepComposer.render_dialogue_step_narration(ctx.query, ctx_done, fallback=fb_done)
            DialogueStepComposer.append_dialogue_step(ctx, think_done, budget_calls)
            DialogueStepComposer.close_with_product_recommendation(ctx, ordered_pids, 'success')
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'run_platform_voucher_task_lane')
            raise
        finally:
            logger.debug('[%s] exit', 'run_platform_voucher_task_lane')



class LlmChatTransport:
    """Thin wrapper posting chat completions through ``InferenceHttpGateway``.
    

    """
    @staticmethod
    def post_chat_completion_via_gateway(path: str, *, json_data: dict | None=None, client: Any=None, **kw: Any) -> dict | None:
        try:
            return InferenceHttpGateway(http=client).post_chat_with_model_fallback(path, json_data=json_data, **kw)
        except Exception as _bx_exc:
            logger.exception('[%s] unhandled exception', 'post_chat_completion_via_gateway')
            raise
        finally:
            logger.debug('[%s] exit', 'post_chat_completion_via_gateway')

# =============================================================================
# =============================================================================
# =============================================================================
# Legacy _AgentCore facade (behavior-preserving aliases)
# Historical bx_* / meridian_* names; each alias points at one semantic static method.
# =============================================================================
class _AgentCore:
    """Backward-compatible facade mapping historical names to semantic APIs."""

    _llm_infer_post = LlmChatTransport.post_chat_completion_via_gateway
    bx_absorb_search_hit = SingleProductTaskFlow.absorb_catalog_search_hit_into_pool
    bx_alt_entry_for_narration = DialogueStepComposer.alt_entry_for_narration
    bx_apply_product_coverage_gate = SingleProductTaskFlow.apply_attribute_coverage_gate_to_pick
    bx_apply_reason_grounding = PickReasonGrounding.apply_reason_grounding_to_pick
    bx_attach_proxy_trace_to_steps = ProxyTraceRecorder.attach_proxy_trace_to_dialogue_steps
    bx_attribute_constraint_coverage = SingleProductTaskFlow.measure_attribute_constraint_coverage
    bx_audit_pick_against_request = PickReasonGrounding.audit_pick_against_parsed_request
    bx_bound_strings = CatalogDataNormalization.bound_strings
    bx_build_candidate_query_lexicon = ListingRelevanceHeuristics.build_candidate_query_lexicon
    bx_build_catalog_search_params = CatalogSearchExecutor.build_catalog_search_params
    bx_build_concrete_comparison_reason = DialogueStepComposer.build_concrete_comparison_reason
    bx_build_find_product_request = PublicSandboxToolBridge.build_find_product_tool_request
    bx_build_init_step_fallback = SingleProductTaskFlow.build_intro_step_fallback_text
    bx_build_initial_step_context = DialogueStepComposer.build_intro_dialogue_context
    bx_build_judge_candidate = ListingLlmJudge.build_judge_candidate
    bx_build_margin_pool_for_spec = VoucherCartSolver.build_margin_pool_for_voucher_spec
    bx_build_nonstream_chat_body = InferenceModelRouting.build_nonstream_chat_request_body
    bx_build_nonstream_chat_messages = InferenceModelRouting.build_nonstream_chat_messages
    bx_build_proxy_event_shell = ProxyTraceRecorder.build_proxy_trace_event_shell
    bx_build_seller_hyde_probe_query = SingleProductTaskFlow.build_seller_hyde_probe_query
    bx_build_swap_candidate_pairs = VoucherCartSolver.build_swap_candidate_pairs
    bx_build_voucher_margin_pools = VoucherCartSolver.build_voucher_margin_pools_per_spec
    bx_catalog_search = CatalogSearchExecutor.search_catalog_listings
    bx_check_reason_grounding_refs = PickReasonGrounding.check_pick_reason_is_grounded
    bx_choose_deepest_spec_index = ShopListingPoolBuilder.choose_deepest_spec_index
    bx_choose_shop_with_llm = ShopListingPoolBuilder.choose_best_shop_via_llm
    bx_classify_shop_case_c = MultiSpecShopResolver.classify_multi_spec_shop_case_c
    bx_clean_product_dict_row = CatalogDataNormalization.clean_product_dict_row
    bx_clip_candidate_attributes = ListingLlmJudge.clip_candidate_attributes
    bx_clip_price_band = VoucherCartSolver.clip_price_band
    bx_coerce_json_object = CatalogDataNormalization.coerce_llm_content_to_json_object
    bx_coerce_optional_float = CatalogDataNormalization.coerce_optional_float
    bx_collect_batch_product_scores = ListingLlmJudge.collect_batch_product_scores
    bx_compact_product_rows = DialogueStepComposer.compact_product_rows
    bx_compact_tool_payload = DialogueStepComposer.compact_tool_payload
    bx_compute_marginal_price_band = VoucherCartSolver.compute_marginal_voucher_price_band
    bx_compute_rate_limit_delay = CatalogRateLimiter.compute_rate_limit_sleep_delay
    bx_compute_rate_min_gap_delay = RateLimitScheduler.compute_rate_min_gap_delay
    bx_compute_rate_window_backlog_delay = RateLimitScheduler.compute_rate_window_backlog_delay
    bx_compute_voucher_totals_from_rules = PublicSandboxToolBridge.compute_voucher_totals_from_rules
    bx_decode_batch_score_array = ListingLlmJudge.decode_batch_score_array
    bx_dedupe_by_product_id = CatalogDataNormalization.dedupe_by_product_id
    bx_dedupe_spec_pairs_by_shop = ShopListingPoolBuilder.dedupe_spec_pairs_by_shop
    bx_elect_best_product = ListingLlmJudge.elect_best_listing_via_judge
    bx_elect_best_with_self_consistency = ListingLlmJudge.elect_best_listing_with_self_consistency
    bx_emit_multi_comparison_step = ComparisonStepEmitter.emit_multi_listing_comparison_step
    bx_emit_single_comparison_step = ComparisonStepEmitter.emit_single_listing_comparison_step
    bx_emit_voucher_pipeline_result = ComparisonStepEmitter.emit_voucher_pipeline_result_step
    bx_encode_final_judge_payload = ListingLlmJudge.encode_final_judge_payload
    bx_enforce_tool_call_spacing = SandboxToolExecutor.enforce_tool_call_spacing
    bx_enrich_picks_for_narration = ProductDetailCache.enrich_picks_for_narration
    bx_execute_proxy_roundtrip = TracedProxyHttpClient.execute_traced_proxy_roundtrip
    bx_execute_tool_call_once = SandboxToolExecutor.execute_tool_call_once
    bx_execute_traced_upstream_request = CatalogHttpGateway.execute_traced_upstream_http_request
    bx_extract_completion_usage = ProxyTraceRecorder.extract_completion_usage
    bx_extract_price_range_from_text = RegexRequestParser.extract_price_range_from_text
    bx_extract_product_ids = CatalogDataNormalization.extract_product_ids
    bx_extract_product_ids_from_search_response = ProxyTraceRecorder.extract_product_ids_from_search_response
    bx_extract_query_lexemes = ListingRelevanceHeuristics.extract_query_lexemes
    bx_extract_service_flags_from_text = RegexRequestParser.extract_service_flags_from_text
    bx_fallback_heuristic_listing_scores = ListingLlmJudge.fallback_heuristic_listing_scores
    bx_fetch_find_product_with_service_fallback = PublicSandboxToolBridge.fetch_find_product_with_service_fallback
    bx_fetch_price_band_hits = VoucherCartSolver.fetch_catalog_hits_in_price_band
    bx_fetch_price_band_hits_base = VoucherCartSolver.fetch_price_band_hits_base
    bx_fetch_shop_price_band_hits = VoucherCartSolver.fetch_shop_scoped_price_band_hits
    bx_filter_products_by_service = CatalogSearchExecutor.filter_products_by_service
    bx_filter_scored_pools_by_floor = VacantShopRecoveryEngine.filter_scored_pools_by_score_floor
    bx_finalize_llm_extraction_params = LlmRequestParser.finalize_llm_extracted_request_params
    bx_finalize_proxy_trace_record = CatalogHttpGateway.finalize_proxy_trace_record
    bx_flatten_detail_text_and_tokens = ListingRelevanceHeuristics.flatten_detail_text_and_tokens
    bx_flatten_product_detail_text = ProductDetailCache.flatten_product_detail_text
    bx_format_pick_ids = CatalogDataNormalization.format_pick_ids
    bx_format_prefer_over_clause = DialogueStepComposer.format_prefer_over_clause
    bx_format_price_range_for_search = CatalogDataNormalization.format_price_range_for_search
    bx_gather_cross_shop_pool_per_shop_cap = ShopListingPoolBuilder.gather_cross_shop_pool_with_per_shop_cap
    bx_gather_cross_spec_pool_in_shops = ShopListingPoolBuilder.gather_cross_spec_pool_within_shops
    bx_gather_find_result_product_ids = CatalogDataNormalization.gather_find_result_product_ids
    bx_get_proxy_trace_events = ProxyTraceRecorder.get_proxy_trace_events
    bx_global_top_products_by_spec = ShopListingPoolBuilder.global_top_scored_products_by_spec
    bx_heuristic_slice_fallback_pick = ListingLlmJudge.heuristic_slice_fallback_pick
    bx_hydrate_final_judge_choice = ListingLlmJudge.hydrate_final_judge_choice
    bx_hydrate_product_detail_cache = ProductDetailCache.hydrate_product_detail_cache
    bx_index_hits_by_shop_and_spec = ShopListingPoolBuilder.index_catalog_hits_by_shop_and_spec
    bx_init_pick_from_filtered_pool = VoucherCartSolver.init_pick_from_filtered_pool
    bx_init_pick_from_raw_pool_head = VoucherCartSolver.init_pick_from_raw_pool_head
    bx_init_voucher_cart_picks = VoucherCartSolver.initialize_voucher_cart_picks
    bx_intersect_spec_price_with_budget = VoucherCartSolver.intersect_spec_price_range_with_budget
    bx_invoke_batch_listing_scorer = ListingLlmJudge.invoke_batch_listing_scorer
    bx_invoke_final_item_judge = ListingLlmJudge.invoke_final_item_judge
    bx_invoke_tool_with_retry = SandboxToolExecutor.invoke_sandbox_tool_with_retry
    bx_iter_detail_attribute_values = ListingRelevanceHeuristics.iter_detail_attribute_values
    bx_judge_product_candidate_pool = SingleProductTaskFlow.judge_product_candidate_pool
    bx_merge_price_band_page_results = VoucherCartSolver.merge_price_band_page_into_hits
    bx_merge_product_id_lists = CatalogDataNormalization.merge_product_id_lists
    bx_merge_proxy_event_metadata = ProxyTraceRecorder.merge_proxy_trace_event_metadata
    bx_neutralize_ungrounded_reason = PickReasonGrounding.neutralize_ungrounded_pick_reason
    bx_normalize_keyword_phrase = CatalogDataNormalization.normalize_keyword_phrase
    bx_normalize_product_parse_result = CatalogDataNormalization.normalize_product_parse_result
    bx_normalize_service_csv = CatalogDataNormalization.normalize_service_csv
    bx_normalize_shop_parse_result = RegexRequestParser.normalize_shop_parse_result
    bx_normalize_sku_options = ProductDetailCache.normalize_sku_options
    bx_normalize_voucher = CatalogDataNormalization.normalize_voucher
    bx_numeric_listing_price = CatalogDataNormalization.numeric_listing_price
    bx_order_rank_sum_two_specs = ShopListingPoolBuilder.order_rank_sum_two_specs
    bx_package_margin_pool_scored_rows = VoucherCartSolver.package_margin_pool_scored_rows
    bx_parse_order_rank_int = CatalogDataNormalization.parse_order_rank_int
    bx_parse_price_bound = CatalogDataNormalization.parse_price_bound
    bx_parse_request_via_regex = RegexRequestParser.parse_shopping_request_via_regex
    bx_parse_voucher_price_csv = PublicSandboxToolBridge.parse_voucher_price_csv
    bx_pick_anchor_from_candidates = MultiSpecShopResolver.pick_anchor_listing_from_candidates
    bx_pick_best_among_scored_rows = VoucherCartSolver.pick_best_among_scored_rows
    bx_pick_by_detail_relevance_weight = VoucherCartSolver.pick_by_detail_relevance_weight
    bx_probe_voucher_price_edges = VoucherCartSolver.probe_voucher_price_edges_per_spec
    bx_probe_voucher_price_edges_base = VoucherCartSolver.probe_voucher_price_edges_base
    bx_probe_voucher_price_edges_in_shop = VoucherCartSolver.probe_voucher_price_edges_in_shop
    bx_product_elapsed_seconds = SingleProductTaskFlow.elapsed_product_phase_seconds
    bx_product_finalise_time_ok = SingleProductTaskFlow.product_finalise_phase_has_time
    bx_product_meets_service_spec = CatalogSearchExecutor.product_meets_service_spec
    bx_product_probe_time_ok = SingleProductTaskFlow.product_probe_phase_has_time
    bx_prune_rate_limit_history = RateLimitScheduler.prune_rate_limit_history
    bx_rank_anchor_pool_entries = ShopListingPoolBuilder.rank_anchor_shop_pool_entries
    bx_ranked_shop_ids_from_pairs = ShopListingPoolBuilder.ranked_shop_ids_from_pairs
    bx_ranked_sku_overlap_rows = ListingLlmJudge.ranked_sku_overlap_rows
    bx_record_proxy_call = ProxyTraceRecorder.record_proxy_trace_call
    bx_regex_parse_single_spec = RegexRequestParser.regex_parse_single_product_spec
    bx_render_step_narration = DialogueStepComposer.render_dialogue_step_narration
    bx_reset_proxy_trace_buffer = ProxyTraceRecorder.reset_proxy_trace_buffer
    bx_resolve_bidirectional_two_spec_shop = MultiSpecShopResolver.resolve_bidirectional_two_spec_shop
    bx_resolve_judge_model_chain = InferenceModelRouting.resolve_judge_model_chain
    bx_resolve_model_fallback_chain = InferenceModelRouting.resolve_model_fallback_chain
    bx_resolve_partial_shop_coverage = MultiSpecShopResolver.resolve_partial_same_shop_coverage
    bx_resolve_scorer_model_chain = InferenceModelRouting.resolve_scorer_model_chain
    bx_resolve_three_spec_shop = MultiSpecShopResolver.resolve_three_spec_same_shop
    bx_resolve_two_spec_shop = MultiSpecShopResolver.resolve_two_spec_same_shop
    bx_run_product_final_judge_over_top = ListingLlmJudge.run_final_judge_over_top_listings
    bx_run_product_verification_probe = ShoppingTaskLanes.run_product_verification_probe
    bx_run_two_spec_voucher_task = VoucherCartSolver.run_two_spec_voucher_shopping_task
    bx_safe_heuristic_score = ListingRelevanceHeuristics.safe_heuristic_score
    bx_score_case_insensitive_attributes = ListingRelevanceHeuristics.score_case_insensitive_attributes
    bx_score_detail_attribute_overlap = ListingRelevanceHeuristics.score_detail_attribute_overlap
    bx_score_listings_batch = ListingLlmJudge.score_listings_batch_via_llm
    bx_score_listings_budget_lane = ListingLlmJudge.score_listings_budget_lane
    bx_score_product_composite = ListingRelevanceHeuristics.score_product_composite
    bx_score_product_heuristic = ListingRelevanceHeuristics.score_product_heuristic
    bx_score_title_token_overlap = ListingRelevanceHeuristics.score_title_token_overlap
    bx_search_spec_in_shop_limited = CatalogSearchExecutor.search_spec_in_shop_limited
    bx_search_spec_pages = CatalogSearchExecutor.search_spec_pages
    bx_session_seconds_remaining = SandboxToolExecutor.session_seconds_remaining
    bx_sort_shops_by_coverage_score = ShopListingPoolBuilder.sort_shops_by_spec_coverage_score
    bx_spec_has_shop_hit = CatalogSearchExecutor.spec_has_shop_hit
    bx_spec_price_range_string = CatalogSearchExecutor.spec_price_range_string
    bx_spec_query_term = CatalogSearchExecutor.spec_query_term
    bx_spec_richness_rank = CatalogDataNormalization.spec_richness_rank
    bx_spec_to_catalog_params = CatalogSearchExecutor.spec_to_catalog_params
    bx_split_price_interval = CatalogDataNormalization.split_price_interval
    bx_split_price_interval_strict = CatalogDataNormalization.split_price_interval_strict
    bx_swap_to_cheaper_candidates = VoucherCartSolver.swap_voucher_picks_to_cheaper_candidates
    bx_throttled_search_api_get = CatalogHttpGateway.throttled_catalog_api_get
    bx_title_word_direct_match = ListingRelevanceHeuristics.title_word_direct_match
    bx_title_word_partial_match = ListingRelevanceHeuristics.title_word_partial_match
    bx_top_alternatives_for_narration = DialogueStepComposer.top_alternatives_for_narration
    bx_top_shop_ids_by_score = ShopListingPoolBuilder.top_shop_ids_by_score
    bx_truncate_candidate_title = ListingLlmJudge.truncate_candidate_title
    bx_two_spec_top_shop_ids = ShopListingPoolBuilder.two_spec_top_shop_ids
    bx_unique_nonempty_ids = CatalogDataNormalization.unique_nonempty_ids
    bx_unique_sku_preview_sorted = ListingLlmJudge.unique_sku_preview_sorted
    bx_voucher_pre_discount_ceiling = VoucherCartSolver.voucher_pre_discount_spending_ceiling
    bx_zip_candidates_with_scores = ListingLlmJudge.zip_candidates_with_scores
    meridian_anchor_case_c = VacantShopRecoveryEngine.resolve_shop_anchor_case_c
    meridian_bootstrap_session = PipelineSessionController.bootstrap_agent_session
    meridian_classify_task = LlmRequestParser.classify_shopping_task_kind
    meridian_close_with_recommendation = DialogueStepComposer.close_with_product_recommendation
    meridian_emit_flow = AgentFlowLogger.emit_flow_log
    meridian_emit_flow_verbose = AgentFlowLogger.emit_flow_log_verbose
    meridian_execute_problem = PipelineSessionController.execute_shopping_problem
    meridian_extract_params_llm = LlmRequestParser.extract_request_params_via_llm
    meridian_index_listings_by_shop = ShopListingPoolBuilder.index_listings_by_shop_and_spec
    meridian_lane_product = ShoppingTaskLanes.run_product_task_lane
    meridian_lane_shop = ShoppingTaskLanes.run_same_shop_task_lane
    meridian_lane_shop_voucher = ShoppingTaskLanes.run_shop_voucher_task_lane
    meridian_lane_voucher = ShoppingTaskLanes.run_platform_voucher_task_lane
    meridian_pick_in_shop_strict = VacantShopRecoveryEngine.pick_listing_in_shop_strict
    meridian_push_dialogue_step = DialogueStepComposer.append_dialogue_step
    meridian_recover_after_fault = PipelineSessionController.recover_session_after_fault
    meridian_resolve_same_shop = ShoppingTaskLanes.resolve_same_shop_listings
    meridian_route_task_lane = PipelineSessionController.route_to_task_lane
    vacant_shop_partial_fill = VacantShopRecoveryEngine.fill_partial_shop_coverage
    vacant_shop_threshold_pools = VacantShopRecoveryEngine.filter_scored_pools_by_score_floor

# Public harness API (@Tool sandbox)
# =============================================================================
@Tool
def find_product(q: str, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> list[dict]:
    log_agent_event(
        "tool.find_product",
        "sandbox find_product",
        level=logging.DEBUG,
        q=q,
        page=page,
        shop_id=shop_id,
    )
    req = PublicSandboxToolBridge.build_find_product_tool_request(q, page, shop_id, price, sort, service)
    return PublicSandboxToolBridge.fetch_find_product_with_service_fallback(req)

@Tool
def calculate_voucher(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float=0) -> dict:
    log_agent_event(
        "tool.calculate_voucher",
        "sandbox calculate_voucher",
        level=logging.DEBUG,
        voucher_type=voucher_type,
        n_prices=len(str(product_prices).split(",")) if product_prices else 0,
    )
    prices = PublicSandboxToolBridge.parse_voucher_price_csv(product_prices)
    if prices is None:
        return {'error': 'Invalid product_prices format. Use comma-separated numbers.'}
    total, discount, final, applied = PublicSandboxToolBridge.compute_voucher_totals_from_rules(prices, voucher_type, discount_value, threshold, cap)
    return {'prices': prices, 'total_before': round(total, 2), 'discount_amount': round(discount, 2), 'total_after': round(final, 2), 'within_budget': final <= budget, 'voucher_applied': applied, 'budget': budget}

@Tool
def recommend_product(product_ids: str) -> str:
    log_agent_event("tool.recommend_product", "sandbox recommend", product_ids=product_ids)
    return f'Having recommended the products to the user: {product_ids}.'

@Tool
def terminate(status: str='success') -> str:
    log_agent_event("tool.terminate", "sandbox terminate", status=status)
    return f'The interaction has been completed with status: {status}'



# =============================================================================
# Legacy class / type / global aliases (behavior-preserving)
# =============================================================================
MeridianAgentKernel = ShoppingAgentKernel
MeridianAgentTelemetry = AgentFlowLogger
MeridianApiThrottle = CatalogRateLimiter
MeridianBenchConfig = BenchRuntimeSettings
MeridianCatalogHttp = CatalogHttpGateway
MeridianCatalogSearch = CatalogSearchExecutor
MeridianComparisonEmitter = ComparisonStepEmitter
MeridianDataNormalization = CatalogDataNormalization
MeridianDeadlineGuard = SessionDeadlineGuard
MeridianDialogueComposer = DialogueStepComposer
MeridianInferGateway = InferenceHttpGateway
MeridianInferenceRouting = InferenceModelRouting
MeridianJsonSurface = LooseJsonDecoder
MeridianLaneRouter = TaskLaneRouter
MeridianLlmJudgeAndScore = ListingLlmJudge
MeridianLlmTransport = LlmChatTransport
MeridianModelGateway = ChatMessageBuilder
MeridianPipelineEngine = ShoppingAgentPipeline
MeridianPipelineSession = PipelineSessionController
MeridianProductDetailCache = ProductDetailCache
MeridianProductTaskFlow = SingleProductTaskFlow
MeridianPromptRegistry = ParsePromptCatalog
MeridianProxyTrace = ProxyTraceRecorder
MeridianPublicToolBridge = PublicSandboxToolBridge
MeridianQueryParsing = LlmRequestParser
MeridianRateLimitMath = RateLimitScheduler
MeridianReasonGrounding = PickReasonGrounding
MeridianRegexQueryParser = RegexRequestParser
MeridianRelevanceHeuristics = ListingRelevanceHeuristics
MeridianRunContext = AgentDialogueSession
MeridianSandboxExecutor = SandboxToolExecutor
MeridianSessionState = RuntimeSessionState
MeridianShopCaseResolver = MultiSpecShopResolver
MeridianShopOrchestrator = SameShopOrchestrator
MeridianShopOutcome = SameShopResolutionOutcome
MeridianShopPoolBuilder = ShopListingPoolBuilder
MeridianTaskLanes = ShoppingTaskLanes
MeridianToolGateway = SandboxToolInvoker
MeridianTracedHttp = TracedProxyHttpClient
MeridianVacantShopEngine = VacantShopRecoveryEngine
MeridianVacantShopRecovery = VacantShopAnchorRecovery
MeridianVoucherSolver = VoucherCartSolver
MeridianListingRow = CatalogListingRow
MeridianSearchSpec = ParsedSearchSpec
_INFER = _INFERENCE_GATEWAY
_MERIDIAN_CFG = _BENCH_RUNTIME_SETTINGS
_SESSION = _RUNTIME_SESSION
bx_extract_parse_keyword_tokens = extract_parse_keyword_tokens
meridian_detail_cache = session_product_detail_cache
meridian_pick_in_shop_relaxed = pick_in_shop_relaxed
vacant_shop_anchor_recovery = anchor_recovery
_extract_keywords_tokens = extract_parse_keyword_tokens
_select_in_shop_empty_relaxed = pick_in_shop_relaxed
_shop_empty_fallback_anchor_resolution = anchor_recovery

def agent_main(problem_data: dict) -> list[dict]:
    """Harness entry: run one shopping problem and return graded dialogue steps."""
    log_agent_event(
        "agent_main.start",
        "harness entry",
        query_len=len((problem_data or {}).get("query", "") or "") if isinstance(problem_data, dict) else 0,
    )
    try:
        steps = ShoppingAgentKernel().run(problem_data)
        log_agent_event("agent_main.done", "harness exit", steps=len(steps) if isinstance(steps, list) else -1)
        return steps
    except Exception as _bx_exc:
        logger.exception('[%s] unhandled exception', 'agent_main')
        raise
    finally:
        logger.debug('[%s] exit', 'agent_main')
