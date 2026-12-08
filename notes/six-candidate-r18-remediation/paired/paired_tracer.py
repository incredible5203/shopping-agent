"""Generic native-episode tracer for the R15 paired behavioral gate.

Every candidate in this repository reaches both inference and the store through
`ProxyClient(...).post(path, json_data=...)` or `.post_verbose(...)`. Test and
reviewer harnesses inject their own proxy classes in many ways (pytest
monkeypatch, `patch.object`, direct assignment, fake `lib15` modules). Instead
of depending on one injection style, this module wraps `builtins.__build_class__`
and instruments every class *created by code whose module file lies under an
instrumented root* (the materialized tree's tests/, reviewer probes and adapted
replays) that defines `post` or `post_verbose` in its own namespace. Wrapped
calls are recorded only at the outermost level per thread, so `post_verbose`
delegating to `post` or subclass `super().post` calls count once.

One episode is one proxy instance, split again whenever the environment step
counter restarts at 1. At finalization the tracer inspects each proxy for a
world-like object (anything exposing `respond` or `handle` plus `calls`) and
copies the world's own outcome attributes (`orders`, `purchases`, `bought`,
`declines`, `finished`, `outcome`, `messages`, `replies`, cart fields). Values
are normalized to JSON without object addresses.

Nothing here alters arguments, return values, exceptions or call order.
"""
from __future__ import annotations

import builtins
import hashlib
import json
import os
import sys
import threading
import types
import weakref

_ORIGINAL_BUILD_CLASS = builtins.__build_class__
_LOCAL = threading.local()
_LOCK = threading.Lock()
ROOTS: tuple[str, ...] = ()
TREE_ROOT = ""
_EPISODES: list[dict] = []
_BY_PROXY: dict[int, dict] = {}
_PROXIES: dict[int, object] = {}
INSTRUMENTED: list[str] = []
# R16: late-call segregation. After a node/case drains its episodes, its proxies
# are finalized; any later call on such a proxy (e.g. from an abandoned harness
# thread that keeps running into a later test) is recorded as a late call with
# its origin scope instead of opening a new episode in the current scope.
SCOPE = None
_FINALIZED = weakref.WeakValueDictionary()
_FINALIZED_STRONG: dict[int, object] = {}
_ORIGIN: dict[int, object] = {}
LATE: list[dict] = []
WORLD_FIELDS = ("orders", "purchases", "bought", "declines", "finished", "outcome", "messages", "replies",
                "cart", "cart_lines", "order_info", "verdict")
MESSAGE_KEYS = ("message", "text", "question", "content", "body", "prompt")
SMALL = 600


def canonical(value):
    return json.dumps(normalize(value), sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def digest(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def normalize(value, depth=0):
    """JSON-safe copy without memory addresses or unordered-set ordering."""
    if depth > 40:
        return "<depth>"
    if value is None or isinstance(value, (bool, int, str)):
        return value
    if isinstance(value, float):
        return value if value == value and value not in (float("inf"), float("-inf")) else repr(value)
    if isinstance(value, dict):
        return {str(key): normalize(item, depth + 1) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [normalize(item, depth + 1) for item in value]
    if isinstance(value, (set, frozenset)):
        items = [normalize(item, depth + 1) for item in value]
        return sorted(items, key=lambda item: json.dumps(item, sort_keys=True, default=str))
    if isinstance(value, bytes):
        return {"bytes_sha256": hashlib.sha256(value).hexdigest()}
    if hasattr(value, "__dict__") and type(value).__name__ in {"SimpleNamespace"}:
        return normalize(vars(value), depth + 1)
    try:
        from decimal import Decimal
        if isinstance(value, Decimal):
            return str(value)
    except Exception:  # pragma: no cover
        pass
    return "<" + type(value).__name__ + ">"


def configure(roots, tree_root):
    global ROOTS, TREE_ROOT
    ROOTS = tuple(os.path.realpath(root) + os.sep for root in roots if root)
    TREE_ROOT = os.path.realpath(tree_root) if tree_root else ""


def _instrumented_origin(globals_):
    filename = globals_.get("__file__") if isinstance(globals_, dict) else None
    if not filename or not ROOTS:
        return None
    path = os.path.realpath(filename)
    return path if path.startswith(ROOTS) else None


def _relative(path):
    if TREE_ROOT and path and os.path.realpath(path).startswith(TREE_ROOT + os.sep):
        return os.path.relpath(os.path.realpath(path), TREE_ROOT)
    return path


_FILE_SHA: dict[str, str] = {}


def _file_sha(path):
    if path not in _FILE_SHA:
        try:
            with open(path, "rb") as handle:
                _FILE_SHA[path] = hashlib.sha256(handle.read()).hexdigest()
        except OSError:
            _FILE_SHA[path] = "unreadable"
    return _FILE_SHA[path]


def _candidate_slot():
    """Identify the native candidate module currently calling the proxy."""
    frame = sys._getframe(2)
    while frame is not None:
        module_globals = frame.f_globals
        if "IMPLEMENTATION_ID" in module_globals and "InferenceModelPolicy" in module_globals:
            filename = module_globals.get("__file__", "") or ""
            relative = _relative(filename)
            row = {"file": relative, "identity": str(module_globals.get("IMPLEMENTATION_ID"))}
            if relative == filename:
                # Outside the tree (e.g. an immutable historical control written to a
                # temporary canonical filename): compare by basename and exact bytes.
                row["file"] = "external:" + os.path.basename(filename)
                row["external_sha256"] = _file_sha(filename)
            return row
        frame = frame.f_back
    return {"file": None, "identity": None}


def _finalized(proxy):
    key = id(proxy)
    return _FINALIZED.get(key) is proxy or _FINALIZED_STRONG.get(key) is proxy


def _thread_origin():
    """Scope active when the calling thread was started (None for the main thread)."""
    thread = threading.current_thread()
    return getattr(thread, "_paired_scope", None) if thread is not threading.main_thread() else None


def _foreign_thread():
    origin = _thread_origin()
    return origin is not None and origin != SCOPE


def _episode_for(proxy, envelope=None):
    key = id(proxy)
    with _LOCK:
        if _finalized(proxy):
            return None
        if _foreign_thread() and key not in _BY_PROXY:
            # A thread started during an earlier node opens a new episode now: late, not this node's.
            return None
        episode = _BY_PROXY.get(key)
        step = envelope.get("step") if isinstance(envelope, dict) else None
        restart = episode is not None and step == 1 and any(row["kind"] == "env" for row in episode["calls"])
        if episode is None or restart:
            episode = {"ordinal": len(_EPISODES), "proxy_class": type(proxy).__name__,
                       "candidate": _candidate_slot(), "calls": [], "proxy_key": key,
                       "scope": SCOPE, "thread": threading.current_thread().name, "pid": os.getpid()}
            _EPISODES.append(episode)
            _BY_PROXY[key] = episode
            _PROXIES[key] = proxy
        return episode


MARKER_WORDS = ("stockout", "out of stock", "sold out", "unavailable", "price_change", "market_event")


def _collect_markers(value, depth, found):
    if depth > 6 or len(found) > 400:
        return
    if isinstance(value, dict):
        for key, item in value.items():
            name = str(key).casefold()
            if "event" in name or name in ("kind", "status", "in_stock_after", "in_stock"):
                if isinstance(item, (str, bool, int)) and not isinstance(item, float):
                    found.append(f"{key}={item}")
                elif isinstance(item, dict) and "kind" in item:
                    found.append(f"{key}.kind={item['kind']}")
            _collect_markers(item, depth + 1, found)
    elif isinstance(value, (list, tuple)):
        for item in value[:50]:
            _collect_markers(item, depth + 1, found)
    elif isinstance(value, str):
        low = value.casefold()
        found.extend("text:" + word for word in MARKER_WORDS if word in low)


def event_markers(value):
    """Compact, de-duplicated event evidence from an observation (R17).

    Loss/event markers (False stock, event kinds, stock/loss/price words) are kept
    before routine `in_stock=True`/status markers; at most 12 distinct markers.
    """
    found = []
    _collect_markers(value, 0, found)
    distinct = list(dict.fromkeys(found))
    routine = lambda marker: marker.endswith("=True") or marker.startswith("status=")
    ordered = [m for m in distinct if not routine(m)] + [m for m in distinct if routine(m)]
    return ordered[:12]


def _unwrap_result(result):
    data, error = result, None
    if hasattr(result, "data") and hasattr(result, "error") and not isinstance(result, dict):
        data, error = result.data, result.error
    return data, error


def _late(proxy, method, path, payload):
    action = payload.get("action") if isinstance(payload, dict) and isinstance(payload.get("action"), dict) else {}
    with _LOCK:
        LATE.append({"origin": _ORIGIN.get(id(proxy), _thread_origin()), "current": SCOPE, "thread": threading.current_thread().name,
                     "method": method, "path": str(path), "name": action.get("name")})


def _record(proxy, method, path, payload, result, exception):
    path = str(path)
    if _finalized(proxy) or (_foreign_thread() and id(proxy) not in _BY_PROXY):
        _late(proxy, method, path, payload)
        return
    if path.endswith("/environment/call") or path == "environment/call":
        envelope = payload if isinstance(payload, dict) else {}
        episode = _episode_for(proxy, envelope)
        action = envelope.get("action") if isinstance(envelope.get("action"), dict) else {}
        data, error = _unwrap_result(result)
        observation = data.get("observation") if isinstance(data, dict) else data
        row = {"kind": "env", "method": method, "step": envelope.get("step"),
               "name": action.get("name"), "args": normalize(action.get("args")),
               "observation_sha256": digest(observation),
               "finished": data.get("finished") if isinstance(data, dict) else None,
               "events": event_markers(observation),
               "error": normalize(error) if error is not None else None,
               "exception": type(exception).__name__ if exception is not None else None}
        text = canonical(observation)
        if isinstance(observation, str) or len(text) <= SMALL:
            row["observation"] = normalize(observation)
        episode["calls"].append(row)
    else:
        episode = _episode_for(proxy)
        model = payload.get("model") if isinstance(payload, dict) else None
        episode["calls"].append({"kind": "inference", "method": method, "model": model,
                                 "tools_offered": bool(isinstance(payload, dict) and payload.get("tools")),
                                 "exception": type(exception).__name__ if exception is not None else None})


def _wrap(function, method):
    def traced(self, path, *args, **kwargs):
        depth = getattr(_LOCAL, "depth", 0)
        _LOCAL.depth = depth + 1
        result = exception = None
        try:
            result = function(self, path, *args, **kwargs)
            return result
        except BaseException as caught:
            exception = caught
            raise
        finally:
            _LOCAL.depth = depth
            if depth == 0:
                payload = kwargs.get("json_data", args[0] if args else None)
                try:
                    _record(self, method, path, payload, result, exception)
                except Exception as failure:  # tracing must never change behavior
                    try:
                        episode = _episode_for(self)
                        if episode is not None:
                            episode["calls"].append({"kind": "trace_error", "error": type(failure).__name__})
                    except Exception:
                        pass
    traced.__name__ = getattr(function, "__name__", method)
    traced.__qualname__ = getattr(function, "__qualname__", method)
    traced.__wrapped__ = function
    traced.__paired_trace__ = True
    return traced


def _build_class(func, name, *bases, **kwargs):
    cls = _ORIGINAL_BUILD_CLASS(func, name, *bases, **kwargs)
    try:
        origin = _instrumented_origin(sys._getframe(1).f_globals)
    except ValueError:
        origin = None
    if origin:
        for method in ("post", "post_verbose"):
            function = cls.__dict__.get(method)
            # Only plain functions: wrapping a staticmethod/classmethod/descriptor
            # would change its binding semantics.
            if isinstance(function, types.FunctionType) and not getattr(function, "__paired_trace__", False):
                setattr(cls, method, _wrap(function, method))
                INSTRUMENTED.append(_relative(origin) + "::" + name + "." + method)
    return cls


_ORIGINAL_START = threading.Thread.start


def _start(self, *args, **kwargs):
    # Remember the scope during which each thread was started (late-call attribution).
    if not hasattr(self, "_paired_scope"):
        self._paired_scope = SCOPE
    return _ORIGINAL_START(self, *args, **kwargs)


def install(roots, tree_root):
    configure(roots, tree_root)
    builtins.__build_class__ = _build_class
    threading.Thread.start = _start


def _world_of(proxy):
    seen = set()
    for value in list(getattr(proxy, "__dict__", {}).values()):
        if id(value) in seen:
            continue
        seen.add(id(value))
        if (hasattr(value, "respond") or hasattr(value, "handle")) and hasattr(value, "calls"):
            return value
    return None


def _world_state(world):
    if world is None:
        return None
    state = {"class": type(world).__name__}
    for field in WORLD_FIELDS:
        try:
            if not hasattr(world, field):
                continue
            value = getattr(world, field)
            if callable(value):
                continue
            state[field] = normalize(value)
        except Exception as failure:
            state[field] = {"unavailable": type(failure).__name__}
    try:
        state["world_calls"] = len(world.calls)
    except Exception:
        pass
    return state


TERMINAL_WORDS = ("order", "checkout", "purchase", "buy", "place")


def terminal(call):
    name = str(call.get("name") or "").casefold()
    args = call.get("args") if isinstance(call.get("args"), dict) else {}
    if name == "finish":
        return args.get("mode") == "buy"
    if "cart" in name and not any(word in name for word in ("checkout", "order")):
        return False
    return any(word in name for word in TERMINAL_WORDS) and not name.startswith(("view", "read", "inspect", "get", "list", "search", "find"))


def summarize(episode, world_state):
    env = [row for row in episode["calls"] if row["kind"] == "env"]
    inference = [row for row in episode["calls"] if row["kind"] == "inference"]
    counts, models = {}, {}
    for row in env:
        counts[str(row["name"])] = counts.get(str(row["name"]), 0) + 1
    for row in inference:
        models[str(row["model"])] = models.get(str(row["model"]), 0) + 1
    dialogue = []
    for row in env:
        args = row["args"] if isinstance(row["args"], dict) else {}
        text = next((args[key] for key in MESSAGE_KEYS if isinstance(args.get(key), str)), None)
        if text is not None:
            dialogue.append({"tool": row["name"], "text": text, "reply": row.get("observation", {"sha256": row["observation_sha256"]})})
    finished = None
    for row in env:
        if row.get("finished") is not None:
            finished = row["finished"]
    return {
        "terminal_calls": [{"name": row["name"], "args": row["args"], "step": row["step"],
                            "observation": row.get("observation", {"sha256": row["observation_sha256"]})}
                           for row in env if terminal(row)],
        "world": world_state,
        "dialogue": dialogue,
        "env_counts": counts,
        "env_steps": len(env),
        "inference_counts": models,
        "inference_calls": len(inference),
        "finished": finished,
        "env_sequence": [[row["name"], row["args"], row["observation_sha256"], row.get("error"), row.get("exception")] for row in env],
        "env_events": [[index, row.get("events")] for index, row in enumerate(env) if row.get("events")],
        "exceptions": [row["exception"] for row in episode["calls"] if row.get("exception")],
        "trace_errors": sum(row["kind"] == "trace_error" for row in episode["calls"]),
    }


def drain():
    """Return finalized episodes since the previous drain and forget proxies."""
    with _LOCK:
        episodes = list(_EPISODES)
        proxies = dict(_PROXIES)
        _EPISODES.clear()
        _BY_PROXY.clear()
        _PROXIES.clear()
    with _LOCK:
        for episode in episodes:
            proxy = proxies.get(episode["proxy_key"])
            if proxy is not None:
                try:
                    _FINALIZED[episode["proxy_key"]] = proxy
                except TypeError:
                    _FINALIZED_STRONG[episode["proxy_key"]] = proxy
                _ORIGIN[episode["proxy_key"]] = episode.get("scope")
    finished = []
    for episode in episodes:
        proxy = proxies.get(episode["proxy_key"])
        world = _world_of(proxy) if proxy is not None else None
        summary = summarize(episode, _world_state(world))
        finished.append({"ordinal": episode["ordinal"], "proxy_class": episode["proxy_class"],
                         "candidate": episode["candidate"], "thread_main": episode.get("thread") == "MainThread",
                         "pid": episode.get("pid"), **summary})
    # Repeated drains of a proxy still alive keep the same world; ordinals restart per drain.
    for index, row in enumerate(finished):
        row["ordinal"] = index
    return finished


CASES: list[dict] = []


def take_late():
    """Return and clear late calls recorded since the previous call."""
    with _LOCK:
        rows = list(LATE)
        LATE.clear()
    return rows


def mark(label):
    """Attribute every episode since the previous mark to one labelled case."""
    CASES.append({"label": str(label), "episodes": drain()})
