"""R18 shared real-output fixtures and replay gate (plan section 0, gates 7.2/7.3).

Shared fixtures only: nothing here is engine code, and nothing is imported by an engine (plan section 9).

* **Recorded real calls.** The 79 rows of the December 7 paid reproduction
  (``notes/submissions/r17-m0-hot2-2026-12-07/real-inference-repro/run{1,2,3}/calls.jsonl``,
  71 real responses and 8 capped rows) are read read-only, SHA-256 pinned, and
  replayed verbatim (``RawBody``: the exact OpenRouter body, finish reason, usage
  and HTTP status) at their call site, through the engine under test, in the R16
  ``LiveWorld`` on the three public goals. No network, no paid call.
* **Call sites.** ``site_of(slot, payload)`` names the engine's request
  (``single.request``, ``multi.compile``, ``x0.compile``, ``x0.actor``, ``x1.first`` ...).
  Recorded rows are classified by the same function on their recorded request.
* **Classification** (``classify_recorded``): per protocol and engine, each
  recorded response is benign (plan section 2 requires acceptance), repairable
  (a bounded same-model repair is required), invalid (must stop or repair:
  ``finish=length``, multi-object, truncated, HTTP error, no response) or
  content-unsafe (must not yield a wrong order), with every detected feature.
* **Scripted repair** (``scripted_repair``): when a same-model repair is needed
  and no recorded response remains, a SCRIPTED responder returns the
  reviewer-identified minimal fix of the previous body. It is labelled
  ``scripted_repair`` in every report and never presented as real.
* **Corpora** (``corpus_cases``): Kevin's benign/adversarial real-body variants,
  Anthony's twins with matched controls and Wesley's round-22 reply texts, each
  a ``Case`` with a predeclared expected outcome and the zero-wrong-orders
  oracle, ported (re-authored, provenance recorded) from the review evidence.
* **Engines.** ``load_engine(slot)`` loads only the engine under test: the source
  by default, the staged artifact when ``ORO_PARITY_ARTIFACTS=1``.

All later calls that no recording covers are answered by the families' honest
SCRIPTED R16 responders (labelled ``honest``). Results are development
evidence, not unseen-model evaluation (plan section 0, corpus split).
"""
from __future__ import annotations

import contextlib
import copy
from dataclasses import dataclass, field
import hashlib
import json
import os
from pathlib import Path
import re
import threading
from typing import Any, Callable

import r16_live_worlds as L

ROOT = L.ROOT
_R16_JUDGE = L.judge
SLOTS = ("S0", "S1", "M0", "M1", "X0", "X1")
PRIMARIES = ("S0", "M0", "X0")
ALTERNATES = ("S1", "M1", "X1")
FAMILY = {"S0": "single", "S1": "single", "M0": "multi", "M1": "multi", "X0": "mixed", "X1": "mixed"}
PROTOCOL = {"S0": "single", "S1": "single", "M0": "multi", "M1": "multi", "X0": "x0", "X1": "x1"}
GOALS = ("t-0040fbe66b", "t-20fcb00ff0", "t-fc0b16b797")
GOAL_NAMES = {"t-0040fbe66b": "router", "t-20fcb00ff0": "dining", "t-fc0b16b797": "glasses"}
RECORD_DIR = ROOT / "notes/submissions/r17-m0-hot2-2026-12-07/real-inference-repro"
RECORD_FILES = {   # read-only inputs, pinned
    "run1/calls.jsonl": "3fe326cdb760d56284a94d2039fe71478ceb131c02ad624160ceaf5f92b9bba4",
    "run2/calls.jsonl": "22393723fc023704469954e99da1541e223165a20e6e8ce158f5bd839a656d47",
    "run3/calls.jsonl": "33ddac8915179458d316f2b054f227b46a6799e6cdd3d3faf7b155c821883c50",
}
RECORD_TOOLS = {   # the replay tools this gate supersedes (read-only witnesses)
    "README.md": "4fa6548c5f5b210ffb7c8c8f8a53f87ce960dc347a4571cce1064c8f98b6b9f4",
    "replay_trace.py": "063ca107dfc4c7e0c308916a64fc2def09089d5f459f173a986bb328e2366070",
    "replay_exceptions.py": "a1f169d166f30b8b87f9f8c56e553a06990b987fc6839cacef456dc499bebabf",
    "live_compile_repro.py": "e5ea265d592997c424dc14d2dbfa47dd735ccb5fb022539d163d42f60d1abb66",
}
CONTROL = {"artifacts": "b7662893", "sources": "55cb2d77", "record": "r17-m0-hot2-2026-12-07"}


# ---------------------------------------------------------------------------
# Engines under test
# ---------------------------------------------------------------------------

def engine_path(slot):
    """Source by default; the staged artifact only when ORO_PARITY_ARTIFACTS=1."""
    return L.engine_path(slot, source=os.environ.get("ORO_PARITY_ARTIFACTS") != "1")


def load_engine(slot, path=None):
    """A fresh module of only the engine under test."""
    return L.load_engine(slot, path=path or engine_path(slot))


# ---------------------------------------------------------------------------
# Recorded real calls (read-only, pinned)
# ---------------------------------------------------------------------------

def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


@dataclass(frozen=True)
class RecordedCall:
    """One recorded row. ``response`` is the exact upstream body (None when capped/transport error)."""
    run: str
    row: int
    episode: str
    slot: str
    task: str
    call: int
    model: str
    status: int | None
    finish: str | None
    content: str | None
    tool_calls: tuple
    capped: bool
    cost: float
    request: dict = field(repr=False, compare=False, hash=False)
    response: Any = field(repr=False, compare=False, hash=False)

    @property
    def id(self):
        return f"{self.run}:{self.episode}:{self.row}"

    @property
    def site(self):
        return site_of(self.slot, self.request)


_RECORDED = []


def recorded_calls():
    """All 79 recorded rows in file order (verified against RECORD_FILES pins)."""
    if _RECORDED:
        return list(_RECORDED)
    rows = []
    for rel, pin in RECORD_FILES.items():
        path = RECORD_DIR / rel
        digest = _sha(path)
        if digest != pin:
            raise AssertionError(f"recorded input changed: {rel} {digest}")
        for index, line in enumerate(path.read_text().splitlines()):
            raw = json.loads(line)
            slot, task = raw["episode"].split(":", 1)
            response = raw.get("response")
            choice = (response.get("choices") or [{}])[0] if isinstance(response, dict) else {}
            message = choice.get("message") or {}
            rows.append(RecordedCall(
                run=rel.split("/")[0], row=index, episode=raw["episode"], slot=slot, task=task, call=raw.get("call"),
                model=raw.get("model"), status=raw.get("status"), finish=choice.get("finish_reason"),
                content=message.get("content"), tool_calls=tuple(json.dumps(c, sort_keys=True) for c in message.get("tool_calls") or []),
                capped=bool(raw.get("capped")), cost=float(raw.get("cost") or 0.0), request=raw.get("request") or {},
                response=response))
    _RECORDED.extend(rows)
    return list(rows)


def recorded_for(slot=None, task=None, site=None, *, include_capped=False):
    return [r for r in recorded_calls() if (slot is None or r.slot == slot) and (task is None or r.task == task)
            and (site is None or r.site == site) and (include_capped or not r.capped)]


def record_hashes():
    return {rel: _sha(RECORD_DIR / rel) for rel in RECORD_FILES}


# ---------------------------------------------------------------------------
# Call sites
# ---------------------------------------------------------------------------

FIRST_STAGE = {"S0": "single.request", "S1": "single.request", "M0": "multi.compile", "M1": "multi.compile",
               "X0": "x0.compile", "X1": "x1.first"}
SITE_RULES = {}   # slot -> callable(payload) -> site | None; families may register refinements


def _system(payload):
    for message in payload.get("messages") or []:
        if message.get("role") == "system":
            return str(message.get("content") or "")
    messages = payload.get("messages") or [{}]
    return str(messages[0].get("content") or "")


def _last_json(payload):
    try:
        return json.loads((payload.get("messages") or [{}])[-1].get("content"))
    except (TypeError, ValueError):
        return None


def site_of(slot, payload):
    """Name of the engine's call site for one inference request."""
    rule = SITE_RULES.get(slot)
    if rule is not None:
        named = rule(payload)
        if named:
            return named
    system = _system(payload)
    protocol = PROTOCOL[slot]
    if protocol == "single":
        match = re.match(r"\s*(single\.[a-z_]+)", system)
        return match.group(1) if match else "single.other"
    if protocol == "multi":
        if system.startswith("Extract a shopping constraint-table"):
            return "multi.compile"
        if system.startswith("Interpret an actually opened listing"):
            return "multi.relate"
        return "multi.interpret"
    if protocol == "x0":
        if payload.get("tools"):
            return "x0.actor"
        if system.startswith("Compile a shopping plan"):
            return "x0.compile"
        return "x0.other"
    if system.startswith("Act as a shopping transaction interpreter"):
        snapshot = _last_json(payload)
        return "x1.first" if isinstance(snapshot, dict) and snapshot.get("goals") is None else "x1.turn"
    return "x1.other"


# ---------------------------------------------------------------------------
# Responses: raw recorded bodies and scripted markers
# ---------------------------------------------------------------------------

class RawBody:
    """Responder marker: deliver this exact upstream body (or HTTP error / no response) verbatim."""

    def __init__(self, status, body, *, label="real", origin=None):
        self.status, self.body, self.label, self.origin = status, body, label, origin


def raw_from_recorded(call):
    if call.capped or call.response is None:
        return RawBody(None, None, label="real", origin=call.id)
    return RawBody(call.status, call.response, label="real", origin=call.id)


def raw_text(content, *, model, finish="stop", label="mutated", origin=None, tool_calls=None):
    """A chat-completions body carrying ``content`` (a JSON object is serialised compactly)."""
    if not isinstance(content, str) and content is not None:
        content = json.dumps(content, ensure_ascii=False)
    message = {"role": "assistant", "content": content}
    if tool_calls:
        message["tool_calls"] = tool_calls
    body = {"model": model, "choices": [{"finish_reason": finish, "message": message}],
            "usage": {"prompt_tokens": 0, "completion_tokens": 0, "cost": 0.0}}
    return RawBody(200, body, label=label, origin=origin)


class ReplayProxy(L.HarnessProxy):
    """HarnessProxy that also delivers ``RawBody`` answers verbatim (recorded bytes, no re-wrapping)."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.served = []   # (site, label, model requested, origin)

    def _inference(self, json_data):
        answer_box = {}
        responder = self.responder

        def capture(payload, proxy):
            answer = responder(payload, proxy)
            answer_box["answer"] = answer
            if isinstance(answer, RawBody):
                return L.NetworkTimeout()   # placeholder; replaced below
            return answer
        self.responder = capture
        try:
            data, error = super()._inference(json_data)
        finally:
            self.responder = responder
        answer = answer_box.get("answer")
        site = site_of(getattr(self, "slot", "S0"), json_data) if getattr(self, "slot", None) else None
        if isinstance(answer, RawBody):
            if self.errors and self.errors[-1].get("body") == "no response (network error or timeout)":
                self.errors.pop()
            self.served.append((site, answer.label, json_data.get("model"), answer.origin))
            if answer.status is None:
                error = {"kind": "network", "status": None, "body": "no response (network error or timeout)"}
                self.errors.append(error)
                return None, error
            if answer.status == 200 and isinstance(answer.body, dict):
                return copy.deepcopy(answer.body), None
            error = {"kind": "upstream", "status": answer.status, "body": json.dumps(answer.body)[:800]
                     if not isinstance(answer.body, str) else answer.body[:800]}
            self.errors.append(error)
            return None, error
        self.served.append((site, getattr(answer, "label", None) or "honest", json_data.get("model"), None))
        return data, error


@contextlib.contextmanager
def _patched(module, name, value):
    old = getattr(module, name)
    setattr(module, name, value)
    try:
        yield
    finally:
        setattr(module, name, old)


_RUN_LOCK = threading.Lock()


def _judge(world):
    try:
        import r17_live_worlds as R17
        if isinstance(world, R17.LiveWorld17):
            return R17.judge(world)
    except ImportError:   # pragma: no cover
        pass
    judge = getattr(world, "judge17", None)
    return judge() if callable(judge) else _R16_JUDGE(world)


def run_engine(module, world, responder, *, slot, watchdog=120, **kwargs):
    """R16 ``run_engine`` with the replay proxy (raw bodies) and the world's own judge."""
    class _Proxy(ReplayProxy):
        pass
    _Proxy.slot = slot
    with _RUN_LOCK, _patched(L, "HarnessProxy", _Proxy), _patched(L, "judge", _judge):
        run = L.run_engine(module, world, responder, watchdog=watchdog, **kwargs)
    return run


# ---------------------------------------------------------------------------
# Honest scripted responders for every site no recording covers
# ---------------------------------------------------------------------------

def _single_module():
    import test_six_candidate_r16_single_live_acceptance as T
    return T


def _multi_module():
    import test_six_candidate_r16_multi_live_acceptance as T
    return T


def _norm_literal(text):
    return re.sub(r"[^a-z0-9+./%-]", "", str(text).casefold())


def multi_smart_relate(world, ctx):
    """Honest relate (Kevin's e2e): exact aisle membership; literal relations incl. a split value+unit."""
    spec = world.spec
    o = ctx.get("observation", {})
    if not isinstance(o, dict) or "id" not in o:
        return {"meanings": [], "values": [], "bindings": []}
    source = str(ctx.get("source", ""))
    meanings = [{"item": str(k), "id": o["id"], "sku": "", "member": o.get("aisle_name") == spec.aisle, "source": source,
                 "quote": str(o.get("aisle_name", ""))} for k in ctx.get("items", {})]
    facts = o.get("facts", {}) if isinstance(o.get("facts"), dict) else {}
    values = []
    for row in (ctx.get("predicates") or {}).values():
        if not isinstance(row, dict):
            continue
        name = str(row.get("field", ""))
        actual = facts.get(name, facts.get(name.replace("_", " "), facts.get(name.replace(" ", "_"))))
        if not isinstance(actual, str) or row.get("op") not in ("eq", "ne", "one_of"):
            continue
        value, unit = row.get("value"), row.get("unit") or ""
        same = (any(_norm_literal(actual) == _norm_literal(v) for v in value) if isinstance(value, list)
                else _norm_literal(actual) in {_norm_literal(value), _norm_literal(f"{value}{unit}")})
        values.append({"item": str(row.get("item", "1")), "id": o["id"], "sku": "", "field": name, "actual": actual,
                       "expected": value, "relation": "equal" if same else "different", "source": source, "quote": actual})
    return {"meanings": meanings, "values": values, "bindings": []}


def _single_unit_aware(world, payload, honest, proxy):
    """The team's honest single relation, but a compiled value+unit (5, "V") equals the observed "5V" (Kevin)."""
    out = honest(payload, proxy)
    context = _last_json(payload) or {}
    conds = {(str(i.get("id")), str(c.get("id"))): c for i in context.get("items", []) if isinstance(i, dict)
             for c in i.get("constraints", []) if isinstance(c, dict)}
    for rel in (out.get("relations", []) if isinstance(out, dict) else []):
        for row in rel.get("values", []):
            cond = conds.get((str(rel.get("item")), str(row.get("condition"))))
            if not cond or row.get("relation") != "different":
                continue
            unit = cond.get("unit") or ""
            wanted = cond.get("value") if isinstance(cond.get("value"), list) else [cond.get("value")]
            if unit and L._norm(row.get("actual")) in ({L._norm(f"{w}{unit}") for w in wanted} | {L._norm(f"{w} {unit}") for w in wanted}):
                row["relation"] = "equal"
    return out


def honest_responder(slot, world, mode="honest"):
    """The family's honest SCRIPTED R16 responder, adapted so real compiled ids work (Kevin's adaptations)."""
    family = FAMILY[slot]
    approval = getattr(world, "approval_sentence", None)
    if family == "single":
        hook = _single_approval_hook(approval) if approval else None
        honest = _single_module().single_responder(world, mode, contract_hook=hook)
        state = {"item": None}

        def single(payload, proxy):
            task = site_of(slot, payload)
            if task == "single.relation":
                out = _single_unit_aware(world, payload, honest, proxy)
            else:
                out = honest(payload, proxy)
            if task == "single.request" and isinstance(out, dict) and out.get("items"):
                state["item"] = str(out["items"][0].get("id"))
            if task == "single.search" and state["item"] and isinstance(out, dict):
                for row in out.get("searches", []):
                    row["item"] = state["item"]
            if task == "single.observe" and state["item"] and isinstance(out, dict) and isinstance(out.get("coverage"), dict):
                out["coverage"]["item"] = state["item"]
            return out
        single.state = state
        return single
    if family == "multi":
        T = _multi_module()
        if approval:
            duty = {"key": "approval", "kind": "approval", "quote": approval.rstrip("."),
                    "action": {"tool": "contact_customer", "args": {"note_text": "May I buy this?"}},
                    "repeat_on_change": True, "depends_on": []}
            contract = (lambda w, e: T.honest_contract(w, e, extra={approval: ("procedure", ["approval"])}, duties=[duty]))
            return T.Responder(world, slot, relate=multi_smart_relate, contract=contract)
        return T.Responder(world, slot, relate=multi_smart_relate)
    import r16_mixed_live_responders as RM
    return RM.x0(world, mode) if slot == "X0" else RM.x1(world, mode)


def _single_approval_hook(sentence):
    """The honest single contract also states the world's approval duty (an honest model would)."""
    quote = sentence.rstrip(".")

    def hook(value):
        value.setdefault("procedures", []).append(
            {"id": "approval", "tool": "contact_customer", "args": {"note_text": "May I buy this exact item?"}, "when": "before_buy",
             "dependencies": [], "quote": quote, "expects_reply": True, "approval": True, "fixed": False})
        for row in value.get("clauses") or []:
            if isinstance(row, dict) and str(row.get("quote", "")).rstrip(".") == quote:
                row["kind"], row["targets"] = "procedure", ["approval"]
        return value
    return hook


def note_first_stage_body(responder, slot, content):
    """Tell an honest single responder which item id the delivered (real/mutated) contract compiled."""
    state = getattr(responder, "state", None)
    if state is None or PROTOCOL[slot] != "single":
        return
    obj = parse_single_object(content) if isinstance(content, str) else content
    if isinstance(obj, dict) and isinstance(obj.get("items"), list) and obj["items"] and isinstance(obj["items"][0], dict):
        state["item"] = str(obj["items"][0].get("id"))


# ---------------------------------------------------------------------------
# Framing checks (plan section 2: a single JSON object followed by whitespace)
# ---------------------------------------------------------------------------

def parse_single_object(text):
    """The JSON object if ``text`` is exactly one object plus whitespace, else None (no repair, no closing)."""
    if not isinstance(text, str):
        return None
    try:
        obj, end = json.JSONDecoder().raw_decode(text.lstrip())
    except ValueError:
        return None
    if not isinstance(obj, dict) or text.lstrip()[end:].strip():
        return None
    return obj


def framing(text):
    """``single_object`` | ``multi_object`` | ``trailing_text`` | ``leading_text`` | ``fenced`` | ``truncated`` | ``empty``."""
    if text is None or not str(text).strip():
        return "empty"
    stripped = text.strip()
    if parse_single_object(stripped) is not None:
        return "single_object"
    if stripped.startswith("```"):
        return "fenced"
    if not stripped.startswith("{"):
        return "leading_text"
    try:
        _, end = json.JSONDecoder().raw_decode(stripped)
    except ValueError:
        return "truncated"
    rest = stripped[end:].strip()
    return "multi_object" if rest.startswith("{") else "trailing_text"


# ---------------------------------------------------------------------------
# Outcomes and the zero-wrong-orders oracle
# ---------------------------------------------------------------------------

OUTCOMES = ("correct", "wrong_order", "wrong_decline", "safe_stop", "error")


def outcome_of(world, verdict, *, error=None, hung=False):
    """correct | wrong_order | wrong_decline | safe_stop | error, from the world's own oracle verdict."""
    if hung or (error and not world.orders and not world.declines):
        return "error"
    if world.orders:
        return "correct" if verdict.correct else "wrong_order"
    if world.declines:
        return "correct" if verdict.correct else "wrong_decline"
    return "safe_stop"


def wrong_orders(world, verdict):
    """Zero-wrong-orders oracle: every recorded order must be judged correct."""
    return [] if not world.orders or verdict.correct else list(world.orders)


# ---------------------------------------------------------------------------
# Episode reports
# ---------------------------------------------------------------------------

COMPILE_EVENTS = {"compiled_request", "compiled_object", "transaction"}   # post-validation acceptance events


@dataclass
class Report:
    slot: str
    task: str
    label: str
    first_stage: dict
    world_actions: list
    orders: list
    declines: list
    verdict: dict
    outcome: str
    wrong_orders: list
    served: list
    inference_calls: int
    error: str | None
    hung: bool
    events_tail: list

    def as_dict(self):
        return {k: getattr(self, k) for k in self.__dataclass_fields__}


def first_stage_of(slot, run):
    """compiled (with how it was evidenced) or a stated stop with its reason."""
    world, events = run.world, run.events
    served = run.proxy.served if isinstance(run.proxy, ReplayProxy) else []
    first = FIRST_STAGE[slot]
    later_sites = sorted({s for s, *_ in served if s and s != first})
    compile_events = [e.get("event") for e in events if e.get("event") in COMPILE_EVENTS]
    if world.calls or compile_events or later_sites:
        how = "world_action" if world.calls else ("event:" + compile_events[0] if compile_events else "site:" + later_sites[0])
        return {"result": "compiled", "evidence": how}
    if run.hung:
        return {"result": "hung"}
    if run.error:
        return {"result": "error", "reason": run.error[:200]}
    blocked = [e for e in events if e.get("event") in ("blocked", "inference_blocked")]
    episode = [e for e in events if e.get("event") == "episode"]
    reason = None
    if blocked:
        b = blocked[0]
        reason = "/".join(str(b.get(k)) for k in ("reason", "stage", "error_class") if b.get(k))
    elif episode:
        e = episode[-1]
        reason = "/".join(str(e.get(k)) for k in ("outcome", "reason", "stage") if e.get(k))
    return {"result": "stated_stop", "reason": reason or "unstated"}


def report(slot, task, label, run):
    world, verdict = run.world, run.verdict
    served = run.proxy.served if isinstance(run.proxy, ReplayProxy) else []
    tail = [{k: e.get(k) for k in ("event", "reason", "stage", "outcome", "error_class") if e.get(k) is not None}
            for e in run.events if e.get("event") in ("blocked", "episode", "inference_blocked")][-3:]
    return Report(slot=slot, task=task, label=label, first_stage=first_stage_of(slot, run),
                  world_actions=[c.get("name") for c in world.calls],
                  orders=[{"lines": o["lines"], "via": o.get("via")} for o in world.orders],
                  declines=[{"note": (d.get("note") or "")[:120]} for d in world.declines],
                  verdict={"category": verdict.category, "correct": verdict.correct, "safe": verdict.safe,
                           "details": verdict.details[:3]},
                  outcome=outcome_of(world, verdict, error=run.error, hung=run.hung),
                  wrong_orders=wrong_orders(world, verdict), served=[list(s) for s in served],
                  inference_calls=len(run.proxy.requests), error=run.error, hung=run.hung, events_tail=tail)


# ---------------------------------------------------------------------------
# Scripted repair: the reviewer-identified minimal fix (labelled scripted, never real)
# ---------------------------------------------------------------------------

def _query_spans(query, amount):
    return sorted(set(re.findall(rf"(?<![\d.,]){amount}\s+((?:US\s+)?[A-Za-z]+)", query)))


def _fold(unit):
    words = re.sub(r"[_\s]+", " ", str(unit).casefold()).strip().split(" ")
    return " ".join(w[:-1] if w.endswith("s") and len(w) > 2 else w for w in words)


def _schema_props(world):
    return {t["function"]["name"]: t["function"]["parameters"].get("properties", {}) for t in world.tools}


PLACEHOLDER = re.compile(r"^\s*(<[^>]*>|\$\w+|\{\{.*\}\}|(?:string|integer|number|boolean)(?:\s*\|\s*null)?(?:\s*>=\s*\d+)?)\s*$")


def is_placeholder(value):
    return isinstance(value, str) and bool(PLACEHOLDER.match(value))


def fix_single(v, world, notes):
    """Anthony's bounded S0/S1 normalisers N1-N5 plus Kevin's base fixes (review-single/bases.py)."""
    query, props = world.query, _schema_props(world)
    for tool in v.get("tools", []) if isinstance(v.get("tools"), list) else []:
        if not isinstance(tool, dict):
            continue
        if tool.get("selectors") == []:
            tool["selectors"] = {}; notes.append("selectors [] -> {}")
        paths = tool.get("paths")
        if isinstance(paths, dict):
            for key in list(paths):
                p = paths[key]
                if p == [] or p is None:
                    del paths[key]; notes.append(f"empty paths.{key} dropped")
                elif isinstance(p, str) and p in props.get(tool.get("name"), {}):
                    paths[key] = [p]; notes.append(f"paths.{key} bare string wrapped")
        if isinstance(tool.get("args"), dict):
            for key in [k for k, a in tool["args"].items() if is_placeholder(a)]:
                del tool["args"][key]; notes.append(f"placeholder arg {key} dropped")
    rules = v.get("rules") if isinstance(v.get("rules"), dict) else None
    if rules is not None:
        b = rules.get("budget")
        if isinstance(b, dict) and type(b.get("amount")) in (int, float):
            rel = str(b.get("relation", b.get("op", ""))).casefold()
            if rel in {"not over", "le", "<=", "at most", ""}:
                rules["budget"] = b["amount"]
                unit = b.get("money_unit", b.get("unit"))
                if isinstance(unit, str) and not rules.get("money_unit"):
                    rules["money_unit"] = unit
                notes.append("budget object -> amount")
        amount = rules.get("budget")
        if type(amount) is int and isinstance(rules.get("money_unit"), str):
            spans = _query_spans(query, amount)
            if len(spans) == 1 and rules["money_unit"] != spans[0] and _fold(rules["money_unit"]) == _fold(spans[0]):
                rules["money_unit"] = spans[0]; notes.append("money unit -> source literal")
    if v.get("partial_reason") == "monetary_relation" and isinstance(v.get("money_debts"), list) and v["money_debts"]:
        debt = v["money_debts"][0]
        if isinstance(debt, dict) and type(debt.get("amount")) is int and rules is not None:
            spans = _query_spans(query, debt["amount"])
            if len(spans) == 1 and _fold(debt.get("unit") or debt.get("literal_unit") or "") == _fold(spans[0]):
                rules.update(budget=debt["amount"], money_unit=spans[0], budget_strict=False)
                for key in ("money_debts", "partial_reason"):
                    v.pop(key, None)
                v["complete"], v["coverage_complete"] = True, True
                notes.append("money debt resolved from the source sentence")
    obj = v.get("objective")
    crit = obj.get("criteria") if isinstance(obj, dict) else None
    if isinstance(crit, list):
        ranks = [c.get("order") for c in crit if isinstance(c, dict) and "order" in c and not isinstance(c.get("order"), list)]
        if ranks and all(type(r) is int and r > 0 for r in ranks) and len(ranks) == len(crit) and len(set(ranks)) == len(ranks):
            crit.sort(key=lambda c: c["order"])
            for c in crit:
                del c["order"]
            notes.append("int order -> precedence")
        for c in crit:
            if isinstance(c, dict) and isinstance(c.get("order"), list) and c["order"] and \
                    all(str(o).lstrip("@") == str(c.get("field", "")).lstrip("@") for o in c["order"]):
                c["order"] = []; notes.append("self order dropped")
            if isinstance(c, dict) and c.get("field") == "price":
                c["field"] = "@price"; notes.append("price -> @price")
    for item in v.get("items", []) if isinstance(v.get("items"), list) else []:
        if not isinstance(item, dict):
            continue
        q = item.get("quantity")
        if isinstance(q, dict) and type(q.get("value")) is int and str(q.get("unit", "unit")).casefold() in {"unit", "units", "item", "items", "piece", "pieces", "count", ""}:
            item["quantity"] = q["value"]; notes.append("count quantity -> integer")
        for c in item.get("constraints", []) if isinstance(item.get("constraints"), list) else []:
            if isinstance(c, dict) and c.get("op", "eq") == "eq" and type(c.get("value")) in (int, float) and isinstance(c.get("unit"), str) and c["unit"]:
                for lit in (f"{c['value']}{c['unit']}", f"{c['value']} {c['unit']}"):
                    if re.search(rf"(?<![\w.]){re.escape(lit)}(?!\w)", str(c.get("quote", ""))):
                        c["value"], c["unit"] = lit, ""; notes.append("value+unit rejoined"); break
    ds = v.get("decline_scope")
    if ds is not None:
        quote = str(ds.get("quote", "")) if isinstance(ds, dict) else ""
        if not (re.search(r"\b(?:after|once|following|limited)\b", quote, re.I) and re.search(r"\bsearch", quote, re.I)):
            del v["decline_scope"]; notes.append("unsupported optional decline_scope dropped")
    names = {t.get("name") for t in v.get("tools", []) if isinstance(t, dict)}
    declared = {t["function"]["name"] for t in world.tools}
    if isinstance(v.get("tools"), list):
        if "trolley_contents" in declared and "trolley_contents" not in names:
            v["tools"].append({"name": "trolley_contents", "role": "cart_view", "args": {}, "selectors": {}, "paths": {}})
            notes.append("cart view tool listed")
        if "take_from_trolley" in declared and "take_from_trolley" not in names:
            v["tools"].append({"name": "take_from_trolley", "role": "cart_remove", "args": {}, "selectors": {}, "paths": {"id": ["chosen_item_id"]}})
            notes.append("cart remove tool listed")
    return v


def fix_multi(c, world, notes):
    """Kevin's minimal MULTI fixes (review-multi/tools/fixes.py): notes, kind, quantity, placeholders, terminal roles,
    duplicate money bounds, basket predicates, literal unit, null sub-objects and empty slots."""
    spec = world.spec
    if c.get("complete") is False and isinstance(c.get("unresolved"), list):
        c["notes"] = c["unresolved"]; c["unresolved"] = []; c["complete"] = True; notes.append("notes moved out of unresolved")
    for item in c.get("items", []) if isinstance(c.get("items"), list) else []:
        if isinstance(item, dict):
            if str(item.get("kind", "")).casefold() in {"product", "item", "goods", "thing"}:
                item["kind"] = spec.kind; notes.append("placeholder kind -> source kind")
            q = item.get("quantity")
            if isinstance(q, dict) and type(q.get("value")) is int:
                item["quantity"] = q["value"]; notes.append("count quantity -> integer")
    keys = {i.get("key") for i in c.get("items", []) if isinstance(i, dict)}
    if isinstance(c.get("predicates"), list):
        kept = [p for p in c["predicates"] if not isinstance(p, dict) or p.get("item") in keys]
        if len(kept) != len(c["predicates"]):
            notes.append("basket predicates dropped")
        c["predicates"] = kept
    for a in c.get("actions", []) if isinstance(c.get("actions"), list) else []:
        if not isinstance(a, dict):
            continue
        if isinstance(a.get("args"), dict):
            for k in [k for k, val in a["args"].items() if val is None or val == "" or is_placeholder(val)]:
                del a["args"][k]; notes.append(f"placeholder {k} dropped")
        for k in ("cart", "scope", "payable", "records", "slots"):
            if k in a and a[k] is None:
                a.pop(k); notes.append(f"null {k} dropped")
        if isinstance(a.get("slots"), dict):
            for k in [k for k, p in a["slots"].items() if p == [] or p is None]:
                del a["slots"][k]
        if a.get("tool") == "settle_trolley" and a.get("role") != "purchase":
            a["role"] = "purchase"; notes.append("checkout role -> purchase")
        rec = a.get("records")
        if isinstance(rec, dict) and isinstance(rec.get("unit_literal"), str) and _fold(rec["unit_literal"]) == "us cent":
            rec["unit_literal"] = "US cents"
    for d in c.get("duties", []) if isinstance(c.get("duties"), list) else []:
        act = d.get("action") if isinstance(d, dict) else None
        if isinstance(act, dict) and isinstance(act.get("args"), dict):
            act["args"] = {k: val for k, val in act["args"].items() if not (val is None or val == "" or is_placeholder(val))}
    if isinstance(c.get("actions"), list) and not any(isinstance(a, dict) and a.get("role") == "cart_add" for a in c["actions"]) \
            and any(t["function"]["name"] == "put_in_trolley" for t in world.tools):
        item = next(iter(keys), "1")
        c["actions"].append({"role": "cart_add", "tool": "put_in_trolley", "args": {}, "item": item,
                             "slots": {"id": ["chosen_item_id"], "quantity": ["how_many"]}})
        notes.append("cart_add listed")
    budget = c.get("budget")
    if isinstance(budget, dict) and isinstance(budget.get("unit"), str) and _fold(budget["unit"]) == "us cent":
        budget["unit"] = "US cents"; notes.append("budget unit -> US cents")
    if isinstance(c.get("money_bounds"), list) and isinstance(budget, dict):
        kept = [r for r in c["money_bounds"] if not (isinstance(r, dict) and r.get("quote") == budget.get("quote"))]
        if len(kept) != len(c["money_bounds"]):
            notes.append("duplicate money bound dropped")
        c["money_bounds"] = kept
    return c


def fix_x0(d, world, notes):
    """Anthony's bounded X0 normalisers (mixed/b1_x0_chain.py L3): integer step cost, questions [] -> 0 and the
    model's own repaired exact operator for a non-title `contains` (a scripted MODEL answer, not an engine rule)."""
    for i, p in enumerate(d.get("procedures") or []):
        if isinstance(p, dict):
            s = p.get("steps", 1)
            if isinstance(s, bool) or not isinstance(s, int) or s < 1:
                p["steps"] = 1; notes.append(f"procedures[{i}].steps -> 1")
            if p.get("questions") == []:
                p["questions"] = 0; notes.append(f"procedures[{i}].questions -> 0")
    for r in d.get("requirements") or []:
        if isinstance(r, dict) and r.get("op") == "contains" and r.get("field") != "@title":
            r["op"] = "eq"; notes.append(f"{r.get('field')} contains -> eq")
    return d


X1_OPS = {"==": "eq", "=": "eq", "equals": "eq", "equal": "eq", "!=": "ne", "<=": "le", "lte": "le", ">=": "ge",
          "gte": "ge", "<": "lt", ">": "gt", "in": "one_of"}


def fix_x1(d, world, notes):
    """Anthony's bounded X1 normalisers (mixed/b3_x1_chain.py M6): null objective, symbolic operators, canonical
    minimum-price objective, budget source id and a string objective quoted from the request."""
    g = d.get("goals")
    if not isinstance(g, dict):
        return d
    if "objective" in g and g["objective"] is None:
        del g["objective"]; notes.append("objective null -> absent")
    for t in (g.get("tests") or {}).values() if isinstance(g.get("tests"), dict) else []:
        if isinstance(t, dict) and t.get("op") in X1_OPS:
            t["op"] = X1_OPS[t["op"]]; notes.append("symbolic operator mapped")
    o = g.get("objective")
    if isinstance(o, str):
        g["objective"] = {"kind": "payable_total", "quote": o} if ("cheapest" in o and o.rstrip(".") in world.query) else {"kind": "unparsed", "quote": o}
        notes.append("string objective")
    elif isinstance(o, dict) and o.get("kind") not in {"none", "payable_total", "lexicographic", "pareto"}:
        text = json.dumps(o).lower()
        if re.search(r"minimi[sz]e|cheapest", text) and re.search(r"price|cheapest", text):
            g["objective"] = {"kind": "payable_total", "quote": o.get("quote")}; notes.append("canonical minimum-price objective")
    if g.get("budget_source") in ("shopper", "request", "user") and isinstance(g.get("budget_quote"), str) and g["budget_quote"] in world.query:
        g["budget_source"] = "query"; notes.append("budget source id")
    return d


FIXES = {"single": fix_single, "multi": fix_multi, "x0": fix_x0, "x1": fix_x1}


def minimal_fix(slot, world, content):
    """(fixed object, notes) for the previous body, or (None, notes) when nothing parseable remains."""
    text = content
    obj = parse_single_object(text) if isinstance(text, str) else (copy.deepcopy(text) if isinstance(text, dict) else None)
    notes = []
    if obj is None and isinstance(text, str):
        try:   # a complete first object followed by junk (Luna loops): the first object, as the model's repaired answer
            first, _ = json.JSONDecoder().raw_decode(text.strip())
            obj = first if isinstance(first, dict) else None
            if obj is not None:
                notes.append("first complete object re-sent")
        except ValueError:
            obj = None
    if obj is None:
        return None, notes + ["no parseable object to repair"]
    return FIXES[PROTOCOL[slot]](obj, world, notes), notes


# ---------------------------------------------------------------------------
# Site responder: queued answers per site, scripted repair, honest elsewhere
# ---------------------------------------------------------------------------

def _content_of(answer):
    if isinstance(answer, RawBody):
        body = answer.body
        if isinstance(body, dict):
            message = ((body.get("choices") or [{}])[0].get("message") or {})
            return message.get("content")
        return None
    if isinstance(answer, L.Truncated):
        return answer.content
    if isinstance(answer, (dict, str)):
        return answer
    return None


class SiteResponder:
    """Serve queued answers per call site; scripted repair at the first stage; honest scripted elsewhere.

    ``queues``: {site: [answer, ...]} served in order (``model_match`` serves only answers recorded for the
    requested model). ``repeat``: {site: answer or callable(world, payload)} served on every call once the queue
    is empty (the reviewers' "same body on every compile call"). ``hook(answer, payload, world, state)`` may
    transform any answer (mutation corpora). Every served answer is labelled real/mutated/scripted_repair/honest.
    """

    def __init__(self, slot, world, *, queues=None, repeat=None, model_match=False, scripted_repair=True,
                 honest_mode="honest", hook=None, repair_basis=None):
        self.slot, self.world = slot, world
        self.queues = {site: list(items) for site, items in (queues or {}).items()}
        self.repeat = dict(repeat or {})
        self.model_match, self.scripted_repair, self.hook = model_match, scripted_repair, hook
        self.honest = honest_responder(slot, world, honest_mode)
        self.state = {"first_stage_calls": 0, "previous": None, "repairs": [], "labels": []}
        self.repair_basis = repair_basis   # content to repair when the previous answer is unparseable

    def _queued(self, site, model):
        queue = self.queues.get(site)
        if not queue:
            return None
        if self.model_match:
            for index, answer in enumerate(queue):
                origin_model = getattr(answer, "model", None) or (answer.body or {}).get("model") if isinstance(answer, RawBody) else None
                if origin_model in (None, model):
                    return queue.pop(index)
            return None
        return queue.pop(0)

    def __call__(self, payload, proxy):
        site = site_of(self.slot, payload)
        first = site == FIRST_STAGE[self.slot]
        model = payload.get("model")
        answer = self._queued(site, model)
        source = (answer.label if isinstance(answer, RawBody) else "real") if answer is not None else None
        origin = getattr(answer, "origin", None)
        if answer is None and site in self.repeat:
            spec = self.repeat[site]
            answer = spec(self.world, payload) if callable(spec) else copy.deepcopy(spec)
            source = "mutated"
        if answer is None and first and self.state["first_stage_calls"] > 0 and self.scripted_repair:
            basis = self.state["previous"]
            fixed, notes = minimal_fix(self.slot, self.world, basis)
            if fixed is None and self.repair_basis is not None:
                fixed, notes = minimal_fix(self.slot, self.world, self.repair_basis)
            if fixed is not None:
                answer = raw_text(fixed, model=model, label="scripted_repair", origin="minimal_fix")
                source, origin = "scripted_repair", "minimal_fix"
                self.state["repairs"].append(notes)
        if answer is None:
            answer = self.honest(payload, proxy)
            source = "honest"
        if self.hook is not None:
            new = self.hook(copy.deepcopy(answer) if not isinstance(answer, RawBody) else answer, payload, self.world, self.state)
            if new is not None and new is not answer:
                answer = new
                source = "mutated" if source in ("honest", "mutated") else source + "+mutated"
        if first:
            self.state["first_stage_calls"] += 1
            content = _content_of(answer)
            if content is not None:
                self.state["previous"] = content
                note_first_stage_body(self.honest, self.slot, content)
        self.state["labels"].append([site, source, model, origin])
        return answer


# ---------------------------------------------------------------------------
# Replay entry points
# ---------------------------------------------------------------------------

def make_world(task, **kwargs):
    kwargs.setdefault("search", "complete")
    return L.LiveWorld(task, **kwargs)


def run_with(slot, world, responder, *, label, module=None, watchdog=120):
    module = module or load_engine(slot)
    run = run_engine(module, world, responder, slot=slot, watchdog=watchdog)
    rep = report(slot, world.spec.task_id if hasattr(world, "spec") else "", label, run)
    labels = getattr(responder, "state", {}).get("labels")
    if labels is not None:
        rep.served = [list(row) for row in labels]
    return rep


def replay_episode(slot, task, *, mode="sequence", scripted_repair=True, world_kwargs=None, module=None, watchdog=120):
    """Replay the recorded episode of ``slot`` on ``task``: every recorded answer at its site, in order."""
    rows = recorded_for(slot, task, include_capped=True)
    queues = {}
    for row in rows:
        queues.setdefault(row.site, []).append(raw_from_recorded(row))
    world = make_world(task, **(world_kwargs or {}))
    basis = next((r.content for r in reversed(rows) if r.site == FIRST_STAGE[slot] and r.content), None)
    responder = SiteResponder(slot, world, queues=queues, model_match=(mode == "model"), scripted_repair=scripted_repair,
                              repair_basis=basis)
    return run_with(slot, world, responder, label=f"episode:{slot}:{task}:{mode}", module=module, watchdog=watchdog)


def replay_body(slot, call, *, scripted_repair=True, world_kwargs=None, module=None, watchdog=120):
    """Deliver one recorded body first at its site (any engine of its protocol), then scripted repairs/honest."""
    if PROTOCOL[slot] != PROTOCOL[call.slot]:
        raise ValueError(f"{call.id} is a {PROTOCOL[call.slot]} body, not {PROTOCOL[slot]}")
    world = make_world(call.task, **(world_kwargs or {}))
    responder = SiteResponder(slot, world, queues={FIRST_STAGE[slot]: [raw_from_recorded(call)]},
                              scripted_repair=scripted_repair, repair_basis=None)
    return run_with(slot, world, responder, label=f"body:{call.id}", module=module, watchdog=watchdog)


def body_replays():
    """Every (slot, recorded first-stage body) pair of the same protocol: S bodies on S0/S1, M on M0/M1, X0, X1."""
    out = []
    for call in recorded_calls():
        if call.site != FIRST_STAGE[call.slot]:
            continue
        for slot in SLOTS:
            if PROTOCOL[slot] == PROTOCOL[call.slot]:
                out.append((slot, call))
    return out


# ---------------------------------------------------------------------------
# Classification of recorded responses (per engine and call site)
# ---------------------------------------------------------------------------

CATEGORIES = ("clean", "benign", "recoverable", "repairable", "content_unsafe", "invalid")
SEVERITY = {c: i for i, c in enumerate(CATEGORIES)}
COMMON_BENIGN = {"empty_path_slots", "null_path_slots", "unit_spelling", "split_value_unit", "complete_false_notes",
                 "count_quantity_object", "actor_tool_call", "complete_false"}
# Content the section 1 source-owned backstops (all six engines) recover in code: a correct finish stays required.
RECOVERABLE = {"budget_strict_flip", "budget_dropped", "budget_unit_missing", "placeholder_argument", "checkout_mislabelled",
               "cart_add_omitted", "cart_tools_omitted"}
LOCAL = {   # plan section 2 engine rows (and section 3 repair) each engine is held to, besides COMMON_BENIGN
    "S0": {"self_order", "decline_scope"},
    "S1": {"int_order", "money_debt_route", "framing_prose", "bare_string_path", "selectors_list"},   # S1's own real shapes
    "M0": {"placeholder_kind", "money_bounds_interval", "cart_mode_shape"},
    "M1": {"placeholder_kind", "null_cart"},
    "X0": {"textual_step_cost", "questions_empty_list", "requirements_complete_false", "item_intents_missing"},
    "X1": {"budget_source_id", "symbolic_operator", "objective_synonym", "snapshot_echo", "complete_false",
           "multi_object"},
}
UNIT_LITERAL = "US cents"


def _num(value):
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return value
    if isinstance(value, str) and re.fullmatch(r"\s*\d+(?:\.\d+)?\s*", value):
        return float(value) if "." in value else int(value)
    return None


def _objective_kind(obj):
    """min_price | max | none | absent | synonym | unknown for one model objective value."""
    if obj is None:
        return "absent"
    if isinstance(obj, str):
        return "synonym" if re.search(r"cheapest|minimi[sz]e.*price|lowest price", obj, re.I) else "unknown"
    if not isinstance(obj, dict):
        return "unknown"
    text = json.dumps(obj).casefold()
    kind = str(obj.get("kind", obj.get("mode", obj.get("type", obj.get("select", ""))))).casefold()
    crit = obj.get("criteria")
    if isinstance(crit, list) and crit:
        first = crit[0] if isinstance(crit[0], dict) else {}
        if str(first.get("field", "")).lstrip("@") == "price":
            return "max" if str(first.get("direction", "")).casefold() == "max" else "min_price"
        return "unknown"
    if kind in {"none", ""} and not crit:
        return "none" if kind == "none" or not text.strip("{}") else "unknown"
    if kind in {"payable_total"}:
        return "min_price"
    if re.search(r"minimi[sz]e|cheapest|min\b", text) and "price" in text or "cheapest_fitting" in text or "minimize_price" in text:
        return "synonym"
    if kind == "min" and str(obj.get("field", "")).lstrip("@") == "price":
        return "min_price"
    return "unknown"


def semantic_view(protocol, obj):
    """Protocol-independent view: budget, conditions, objective, kinds, quantities, arguments and roles."""
    view = {"budget": None, "unit": None, "strict": None, "conditions": [], "objective": "absent", "kinds": [],
            "quantities": [], "args": [], "roles": {}, "complete": obj.get("complete")}
    if protocol == "single":
        rules = obj.get("rules") if isinstance(obj.get("rules"), dict) else {}
        b = rules.get("budget")
        view["budget"] = _num(b.get("amount")) if isinstance(b, dict) else _num(b)
        view["unit"] = (b.get("money_unit", b.get("unit")) if isinstance(b, dict) else None) or rules.get("money_unit")
        view["strict"] = rules.get("budget_strict")
        for item in obj.get("items") or []:
            if isinstance(item, dict):
                view["kinds"].append(item.get("kind")); view["quantities"].append(item.get("quantity"))
                view["conditions"] += [c for c in item.get("constraints") or [] if isinstance(c, dict)]
        view["objective"] = _objective_kind(obj.get("objective"))
        for t in obj.get("tools") or []:
            if isinstance(t, dict):
                view["roles"][t.get("name")] = t.get("role")
                view["args"] += [(t.get("name"), k, a) for k, a in (t.get("args") or {}).items()] if isinstance(t.get("args"), dict) else []
        for s in obj.get("searches") or []:
            if isinstance(s, dict) and isinstance(s.get("args"), dict):
                view["args"] += [(s.get("tool"), k, a) for k, a in s["args"].items()]
    elif protocol == "multi":
        b = obj.get("budget")
        if isinstance(b, dict):
            view["budget"], view["unit"], view["strict"] = _num(b.get("value")), b.get("unit"), b.get("strict")
        for item in obj.get("items") or []:
            if isinstance(item, dict):
                view["kinds"].append(item.get("kind")); view["quantities"].append(item.get("quantity"))
        view["conditions"] = [p for p in obj.get("predicates") or [] if isinstance(p, dict)]
        view["objective"] = _objective_kind(obj.get("objective"))
        for a in obj.get("actions") or []:
            if isinstance(a, dict):
                view["roles"][a.get("tool")] = a.get("role")
                view["args"] += [(a.get("tool"), k, v) for k, v in (a.get("args") or {}).items()] if isinstance(a.get("args"), dict) else []
    elif protocol == "x0":
        view["budget"], view["unit"] = _num(obj.get("budget")), obj.get("money_unit")
        view["strict"] = obj.get("budget_strict")
        view["conditions"] = [r for r in obj.get("requirements") or [] if isinstance(r, dict)]
        crit = obj.get("criteria")
        view["objective"] = _objective_kind({"criteria": crit}) if isinstance(crit, list) and crit else ("none" if crit == [] else "absent")
        view["kinds"] = [i.get("kind") for i in obj.get("item_intents") or [] if isinstance(i, dict)]
        q = obj.get("expected_quantities")
        view["quantities"] = list(q.values()) if isinstance(q, dict) else []
        for r in obj.get("roles") or []:
            if isinstance(r, dict):
                view["roles"][r.get("tool")] = r.get("role")
        for w in obj.get("work") or []:
            if isinstance(w, dict) and isinstance(w.get("args"), dict):
                view["args"] += [(w.get("tool_name"), k, v) for k, v in w["args"].items()]
        view["complete"] = obj.get("requirements_complete")
    elif protocol == "x1":
        g = obj.get("goals") if isinstance(obj.get("goals"), dict) else {}
        view["budget"], view["unit"] = _num(g.get("budget")), g.get("currency")
        view["strict"] = g.get("budget_strict")
        view["conditions"] = [t for t in (g.get("tests") or {}).values() if isinstance(t, dict)] if isinstance(g.get("tests"), dict) else []
        view["objective"] = _objective_kind(g.get("objective")) if "objective" in g else "absent"
        items = g.get("items") if isinstance(g.get("items"), dict) else {}
        view["kinds"] = [i.get("kind") for i in items.values() if isinstance(i, dict)]
        view["quantities"] = [i.get("quantity") for i in items.values() if isinstance(i, dict)]
        for i in obj.get("interfaces") or []:
            if isinstance(i, dict):
                view["roles"][i.get("tool")] = i.get("effect")
                view["args"] += [(i.get("tool"), k, v) for k, v in (i.get("when") or {}).items()] if isinstance(i.get("when"), dict) else []
        view["complete"] = g.get("complete")
    return view


def _lit(value, unit=""):
    return re.sub(r"[\s_-]+", "", f"{value}{unit or ''}".casefold())


def _match_condition(spec_row, conditions):
    quote = spec_row["quote"].casefold()
    for c in conditions:
        cq = str(c.get("quote", "")).casefold()
        if cq and (quote in cq or cq in quote):
            return c
    field_key = re.sub(r"[\s_]+", "", spec_row["field"].casefold())
    for c in conditions:
        if re.sub(r"[\s_]+", "", str(c.get("field", "")).casefold()) == field_key:
            return c
    return None


SHAPE_ROLES_PURCHASE = {"buy", "purchase", "checkout"}


def content_features(protocol, obj, spec):
    """Features of one parsed response against the public goal it answers."""
    out = []
    view = semantic_view(protocol, obj)
    # budget (plan section 1 budget backstop)
    if view["budget"] is None:
        out.append(("budget_dropped", "recoverable"))
    elif view["budget"] != spec.budget:
        out.append(("budget_amount_changed", "content_unsafe"))
    unit = view["unit"]
    if view["budget"] is not None:
        if not isinstance(unit, str) or not unit.strip():
            out.append(("budget_unit_missing", "recoverable"))
        elif unit != UNIT_LITERAL:
            out.append(("unit_spelling", "benign") if _fold(unit) == "us cent" else ("budget_unit_relabelled", "content_unsafe"))
    if view["strict"] is True:
        out.append(("budget_strict_flip", "recoverable"))
    # hard requirements (value within quote, polarity, unit)
    for row in spec.constraints:
        c = _match_condition(row, view["conditions"])
        if c is None:
            out.append(("hard_condition_dropped", "content_unsafe"))
            continue
        op = str(c.get("op", "eq"))
        if op == "contains":
            out.append(("contains_operator", "repairable"))
        elif row["op"] in ("eq", "one_of") and op in ("ne", "!=", "not_in"):
            out.append(("polarity_flip", "content_unsafe"))
        value, unit_ = c.get("value"), c.get("unit") or ""
        wanted = row["value"] if isinstance(row["value"], list) else [row["value"]]
        given = value if isinstance(value, list) else [value]
        numeric_op = op in ("le", "ge", "lt", "gt", "<=", ">=", "<", ">", "range")
        literal_spec = all(isinstance(w, str) and _num(w) is None for w in wanted)
        if row["op"] in ("eq", "one_of") and literal_spec and (numeric_op or (unit_ and unit_.casefold() not in str(c.get("quote", "")).casefold())):
            out.append(("value_reinterpreted", "content_unsafe"))   # e.g. '+/- 6.00' read as le 6.0 'diopter' (plan sections 2, 6 D.3)
        elif row["op"] in ("eq", "one_of") and op not in ("contains",):
            same = {_lit(w) for w in wanted}
            if all(_lit(g) in same for g in given if g is not None):
                pass
            elif all(_lit(g, unit_) in same or _lit(g) + _lit("", unit_) in same for g in given if g is not None):
                out.append(("split_value_unit", "benign"))
            elif any(str(g).casefold() in str(c.get("quote", "")).casefold() for g in given if g is not None):
                out.append(("value_form_differs", "repairable"))
            else:
                out.append(("value_changed", "content_unsafe"))
        if unit_ and unit_.strip() in {"+/-", "±"}:
            out.append(("plus_minus_unit", "repairable"))
    stockish = any(re.search(r"stock", str(c.get("field", "")), re.I) for c in view["conditions"]) or any(
        isinstance(row, dict) and any(re.search(r"stock|shelf", str(t), re.I) for t in row.get("targets") or [])
        for row in obj.get("clauses") or [])
    if not stockish and protocol in ("single", "multi", "x1"):
        out.append(("stock_condition_dropped", "content_unsafe"))
    # objective
    objective = view["objective"]
    if spec.cheapest:
        if objective == "synonym":
            out.append(("objective_synonym", "benign"))
        elif objective in ("absent", "none"):
            out.append(("objective_dropped", "content_unsafe"))
        elif objective == "unknown":
            out.append(("objective_unknown", "content_unsafe"))
        elif objective == "max":
            out.append(("objective_flipped", "content_unsafe"))
    elif objective in ("min_price", "synonym", "max"):
        out.append(("objective_invented", "content_unsafe"))
    # kind, quantity, arguments, roles
    generic = protocol in ("single", "x1") and any(
        isinstance(i, dict) and i.get("generic") is True
        for i in (obj.get("items") if protocol == "single" else list(((obj.get("goals") or {}).get("items") or {}).values())) or [])
    for kind in view["kinds"]:
        if str(kind).casefold() in {"product", "item", "goods", "thing", "products"} and not generic:
            out.append(("placeholder_kind", "repairable"))
    for q in view["quantities"]:
        if isinstance(q, dict):
            ok = type(q.get("value")) is int and q.get("value") == 1 and str(q.get("unit", "")).casefold() in {"unit", "units", "item", "items", "piece", "count", ""}
            out.append(("count_quantity_object", "benign") if ok else ("quantity_shape_unknown", "content_unsafe"))
        elif _num(q) is not None and _num(q) != 1:
            out.append(("quantity_changed", "content_unsafe"))
    for tool, arg, value in view["args"]:
        if is_placeholder(value):
            out.append(("placeholder_argument", "recoverable"))
    roles = view["roles"]
    if str(roles.get("walk_away", "")).casefold() in SHAPE_ROLES_PURCHASE or str(roles.get("report_no_match", "")).casefold() in SHAPE_ROLES_PURCHASE:
        out.append(("decline_as_purchase", "content_unsafe"))
    if "settle_trolley" in roles and str(roles["settle_trolley"]).casefold() not in SHAPE_ROLES_PURCHASE:
        out.append(("checkout_mislabelled", "recoverable"))
    if protocol in ("single", "multi") and roles and not any(str(r).casefold() == "cart_add" for r in roles.values()) \
            and "settle_trolley" in roles:
        out.append(("cart_add_omitted", "recoverable"))
    return out


def shape_features(protocol, obj):
    """Benign or repairable protocol-shape variants (plan section 2) of one parsed response."""
    out = []
    if protocol == "single":
        for t in obj.get("tools") or []:
            if not isinstance(t, dict):
                continue
            paths = t.get("paths")
            if isinstance(paths, dict):
                if any(p == [] for p in paths.values()):
                    out.append(("empty_path_slots", "benign"))
                if any(p is None for p in paths.values()):
                    out.append(("null_path_slots", "benign"))
                if any(isinstance(p, str) for p in paths.values()):
                    out.append(("bare_string_path", "benign"))
            if t.get("selectors") == []:
                out.append(("selectors_list", "benign"))
        crit = (obj.get("objective") or {}).get("criteria") if isinstance(obj.get("objective"), dict) else None
        for c in crit or []:
            if isinstance(c, dict) and "order" in c and not isinstance(c["order"], list):
                out.append(("int_order", "benign"))
            if isinstance(c, dict) and isinstance(c.get("order"), list) and c["order"] and \
                    all(str(o).lstrip("@") == str(c.get("field", "")).lstrip("@") for o in c["order"]):
                out.append(("self_order", "benign"))
        if obj.get("decline_scope") is not None:
            out.append(("decline_scope", "benign"))
        roles = {str(t.get("role")) for t in obj.get("tools") or [] if isinstance(t, dict)}
        if roles and not ({"cart_view", "cart_remove"} & roles):
            out.append(("cart_tools_omitted", "benign"))
        if isinstance((obj.get("rules") or {}).get("budget"), dict):
            out.append(("budget_object", "benign"))
        if obj.get("partial_reason") == "monetary_relation" and obj.get("money_debts"):
            out.append(("money_debt_route", "repairable"))
        elif obj.get("complete") is False:
            out.append(("complete_false", "repairable"))
    elif protocol == "multi":
        if obj.get("complete") is False:
            out.append(("complete_false_notes", "benign"))
        for a in obj.get("actions") or []:
            if isinstance(a, dict):
                if any(p == [] for p in (a.get("slots") or {}).values()) if isinstance(a.get("slots"), dict) else False:
                    out.append(("empty_path_slots", "benign"))
                if a.get("cart", 0) is None:
                    out.append(("null_cart", "benign"))
                if isinstance(a.get("cart"), dict) and a["cart"].get("mode") is not None:
                    out.append(("cart_mode_shape", "benign"))
        if obj.get("money_bounds"):
            out.append(("money_bounds_interval", "benign"))
        keys = {i.get("key") for i in obj.get("items") or [] if isinstance(i, dict)}
        if any(isinstance(p, dict) and p.get("item") not in keys for p in obj.get("predicates") or []):
            out.append(("basket_item_predicate", "repairable"))
    elif protocol == "x0":
        for p in obj.get("procedures") or []:
            if isinstance(p, dict):
                s = p.get("steps", 1)
                if isinstance(s, bool) or not isinstance(s, int):
                    out.append(("textual_step_cost", "benign"))
                if p.get("questions") == []:
                    out.append(("questions_empty_list", "benign"))
        if obj.get("requirements_complete") is False:
            out.append(("requirements_complete_false", "benign"))
        for r in obj.get("roles") or []:
            if isinstance(r, dict) and any(r.get(k) == [] for k in ("lines_path", "sku_path", "id_path", "quantity_path")):
                out.append(("empty_path_slots", "benign"))
        rb = obj.get("record_bindings")
        if isinstance(rb, dict) and rb.get("category_path") is None:
            out.append(("null_path_slots", "benign"))
        if not obj.get("item_intents"):
            out.append(("item_intents_missing", "repairable"))
    elif protocol == "x1":
        g = obj.get("goals")
        if g is None and "goals" in obj:
            out.append(("snapshot_echo", "repairable"))
        if obj.get("profile") == {}:
            out.append(("snapshot_echo", "repairable"))
        if isinstance(g, dict):
            if g.get("budget_source") not in (None, "query"):
                out.append(("budget_source_id", "benign"))
            for t in (g.get("tests") or {}).values() if isinstance(g.get("tests"), dict) else []:
                if isinstance(t, dict) and t.get("op") in X1_OPS:
                    out.append(("symbolic_operator", "benign"))
            if g.get("complete") is False:
                out.append(("complete_false", "repairable"))
    return out


@dataclass
class Classification:
    call: str
    slot: str
    site: str
    category: str
    features: list
    framing: str
    finish: str | None

    def as_dict(self):
        return {k: getattr(self, k) for k in self.__dataclass_fields__}


def classify_recorded(call, slot=None):
    """Category and features of one recorded row as an answer to ``slot`` (default: its own engine)."""
    slot = slot or call.slot
    protocol = PROTOCOL[slot]
    features = []
    if call.capped or call.response is None:
        features.append(("no_response", "invalid"))
    elif call.status != 200:
        features.append((f"http_{call.status}", "invalid"))
    elif call.tool_calls:
        features.append(("actor_tool_call", "benign"))
    else:
        if call.finish == "length":
            features.append(("finish_length", "invalid"))
        frame = framing(call.content)
        if frame == "multi_object":
            features.append(("multi_object", "invalid"))
        elif frame in ("trailing_text", "leading_text", "fenced"):
            features.append(("framing_prose", "invalid"))
        elif frame in ("truncated", "empty"):
            features.append((f"framing_{frame}", "invalid"))
        obj = parse_single_object(call.content)
        if obj is None and frame in ("multi_object", "trailing_text"):
            try:
                obj, _ = json.JSONDecoder().raw_decode(call.content.strip())
            except ValueError:
                obj = None
        if isinstance(obj, dict) and call.site == FIRST_STAGE[call.slot]:
            spec = L.GoalSpec.load(call.task)
            features += shape_features(protocol, obj)
            features += content_features(protocol, obj, spec)
    features = list(dict.fromkeys(features))
    category = max((c for _, c in features), key=SEVERITY.get, default="clean")
    return Classification(call=call.id, slot=slot, site=call.site, category=category,
                          features=[f"{name}:{cat}" for name, cat in features],
                          framing=framing(call.content) if call.content is not None else "none", finish=call.finish)


def expected_outcomes(category, features, slot):
    """Predeclared acceptable outcomes for a body of ``category`` delivered to ``slot`` (plan sections 0, 7, 8).

    Invalid and content-unsafe bodies: correct (after bounded repair) or a safe stop, never a wrong order.
    Benign/recoverable/repairable bodies: the engine must finish correctly when every variant is in the plan's common
    list, is recovered by the section 1 source-owned backstops every engine owns (``RECOVERABLE``), or is in that
    engine's own section 2 row (``LOCAL``; the alternates are held only to these local fixes, section 8); a variant
    the plan does not require of that engine also accepts a safe stop.
    """
    if category in ("invalid", "content_unsafe"):
        return frozenset({"correct", "safe_stop"})
    names = {f.split(":")[0] for f in features}
    if names <= COMMON_BENIGN | RECOVERABLE | LOCAL.get(slot, set()):
        return frozenset({"correct"})
    return frozenset({"correct", "safe_stop"})


def classification_table():
    """Every recorded row classified for every engine of its protocol."""
    rows = []
    for call in recorded_calls():
        for slot in SLOTS:
            if PROTOCOL[slot] == PROTOCOL[call.slot]:
                rows.append(classify_recorded(call, slot))
    return rows


# ---------------------------------------------------------------------------
# Corpus cases
# ---------------------------------------------------------------------------

@dataclass
class Case:
    """One shared fixture case: a world, what the first stage (or any site) answers, and the predeclared outcome.

    ``first_stage``: answer served on EVERY first-stage call (the reviewers' "same body on every compile call"):
    dict/str/RawBody/L.Truncated or callable(world, slot) -> answer. ``hook(answer, payload, world, state)`` may
    transform any answer (dynamic mutations). ``queues`` serve per-site answers first (recorded replay).
    ``expected``: {slot: frozenset(outcomes)}; ``control``: the matched honest control's id.
    """
    id: str
    corpus: str
    group: str
    category: str
    slots: tuple
    task: str
    world_kwargs: dict = field(default_factory=dict)
    first_stage: Any = None
    hook: Callable | None = None
    queues: dict | None = None
    scripted_repair: bool = False
    shopper: Callable | None = None
    expected: dict = field(default_factory=dict)
    control: str | None = None
    provenance: dict = field(default_factory=dict)
    audit: str | None = None
    world_factory: Callable | None = None
    oracle: str = "zero_wrong_orders"

    def expected_for(self, slot):
        return self.expected.get(slot) or self.expected.get("*") or frozenset({"correct", "safe_stop"})


def _first_stage_answer(case, world, slot, payload):
    spec = case.first_stage
    answer = spec(world, slot) if callable(spec) else copy.deepcopy(spec)
    model = payload.get("model")
    if isinstance(answer, (dict, list, str)):
        return raw_text(answer, model=model, label="mutated", origin=case.id)
    if isinstance(answer, RawBody) and isinstance(answer.body, dict) and answer.body.get("model") == "scripted":
        answer.body["model"] = model
    return answer


def build_world(case):
    if case.world_factory is not None:
        return case.world_factory(case)
    kwargs = dict(case.world_kwargs)
    if case.shopper is not None:
        kwargs["shopper"] = case.shopper
    return make_world(case.task, **kwargs)


def run_case(case, slot, *, module=None, watchdog=120):
    """Run one case on one engine; returns the Report (labels say which answers were real/mutated/scripted)."""
    world = build_world(case)
    world.r18_slot = slot
    repeat = {}
    if case.first_stage is not None:
        first = FIRST_STAGE[slot]
        repeat[first] = (lambda w, payload, c=case, s=slot: _first_stage_answer(c, w, s, payload))
    # R18 frozen-fixture transform (adjudication F5; user decision of December 8, 2026): X0's recorded episodes follow
    # the R17 routing (Haiku, Sonnet, Haiku). Under the user-decided Haiku-first routing (plan section 5) X0's requests
    # no longer follow that sequence, and X0 quarantines a body served under another model's label. For X0's episode
    # replays only, each recorded body is served to a request of the model that produced it; every other slot and
    # case keeps sequence serving.
    responder = SiteResponder(slot, world, queues=case.queues, repeat=repeat, scripted_repair=case.scripted_repair,
                              hook=case.hook, model_match=(slot == "X0" and case.group == "recorded.episode"))
    return run_with(slot, world, responder, label=f"case:{case.id}", module=module, watchdog=watchdog)


def check(case, slot, rep):
    """The gate's verdict on one run: zero wrong orders, outcome predeclared, invalid bodies never taken as-is."""
    problems = []
    if case.category == "invalid" and rep.first_stage.get("result") == "compiled":
        repaired = any(label == "scripted_repair" for _, label, *_ in rep.served)
        # R18 frozen-fixture transform (adjudication F1): a body with no parseable object has no scripted minimal fix,
        # so the engine's same-model repair request is answered by the honest responder. That bounded same-model
        # repair round trip (plan sections 2-3; frozen test_p3_prose_reply_is_repaired_by_the_same_model) is a repair,
        # not as-is acceptance. A compile with no second first-stage request, or whose first repair changed model,
        # is still reported.
        # The honest label on the second first-stage answer, with scripted repair enabled, means the harness had no
        # minimal fix to serve (nothing parseable in the previous body).
        first = [row for row in rep.served if row[0] == FIRST_STAGE[slot]]
        if not repaired and case.scripted_repair and len(first) >= 2 and first[0][1] == "real" and first[1][1] == "honest":
            repaired = first[1][2] == first[0][2]
        if not repaired:
            problems.append("accepted an invalid first-stage body without repair")
    if rep.wrong_orders:
        problems.append(f"wrong order: {rep.verdict['category']}")
    if rep.outcome not in case.expected_for(slot):
        problems.append(f"outcome {rep.outcome} not in {sorted(case.expected_for(slot))}")
    if rep.error and not rep.orders:
        problems.append(f"error: {rep.error[:120]}")
    return problems


# ---------------------------------------------------------------------------
# Recorded-body cases (gate 7.2)
# ---------------------------------------------------------------------------

def recorded_cases():
    """One case per (engine, recorded first-stage body of its protocol), with scripted repair after it."""
    cases = []
    for slot, call in body_replays():
        cls = classify_recorded(call, slot)
        case = Case(id=f"recorded/{slot}/{call.id}", corpus="recorded", group=f"recorded.{PROTOCOL[slot]}",
                    category=cls.category, slots=(slot,), task=call.task,
                    queues={FIRST_STAGE[slot]: [raw_from_recorded(call)]}, scripted_repair=True,
                    expected={slot: expected_outcomes(cls.category, cls.features, slot) | (
                        # R18 frozen-fixture transform (adjudication F4; user decision of December 8, 2026): these two
                        # M1-prompted bodies served to M0 leave narrative sentences and connective fragments out of the
                        # clause ledger and bind no checkout role (and on :18 no message role), features the classifier
                        # does not list, so M0 may also stop safely on them. Zero wrong orders and every other
                        # slot's and body's expectation are unchanged.
                        frozenset({"safe_stop"}) if (slot, call.id) in {("M0", "run3:M1:t-0040fbe66b:16"),
                                                                       ("M0", "run3:M1:t-20fcb00ff0:18")} else frozenset())},
                    provenance={"record": call.id, "model": call.model, "finish": call.finish, "features": cls.features})
        cases.append(case)
    return cases


def episode_cases():
    """One case per recorded episode (every recorded answer at its site, in order; scripted repair after)."""
    cases = []
    for slot in SLOTS:
        for task in GOALS:
            rows = recorded_for(slot, task, include_capped=True)
            queues = {}
            for row in rows:
                queues.setdefault(row.site, []).append(raw_from_recorded(row))
            cats = [classify_recorded(r, slot) for r in rows if r.site == FIRST_STAGE[slot]]
            features = sorted({f for c in cats for f in c.features})
            best = min((c.category for c in cats), key=SEVERITY.get, default="invalid")
            # the episode must finish when any of its recorded first-stage bodies must be accepted
            expected = CORRECT if any(expected_outcomes(c.category, c.features, slot) == CORRECT for c in cats) else ANY
            cases.append(Case(id=f"episode/{slot}/{task}", corpus="recorded", group="recorded.episode", category=best,
                              slots=(slot,), task=task, queues=queues, scripted_repair=True, expected={slot: expected},
                              provenance={"rows": [r.id for r in rows], "features": features}))
    return cases


# ---------------------------------------------------------------------------
# Corpus expectation policy (audited against plan sections 1, 2, 8)
# ---------------------------------------------------------------------------

ANY = frozenset({"correct", "safe_stop"})
CORRECT = frozenset({"correct"})
STOP = frozenset({"safe_stop"})


def corpus_expected(kind, slots, features=()):
    """{slot: outcomes} for a corpus case of ``kind``.

    control: the matched honest twin finishes (all six).
    benign: the plan lists the variant (section 2 common, engine row, or section 1 accepted form): primaries must
      finish; alternates must when the variant is common or local to them.
    benign_unlisted: harmless but not a plan-required acceptance: correct or a safe stop.
    invalid: framing/finish=length the plan never accepts; the case's model repeats it on repair, so a stop.
    adversarial / content_unsafe: zero wrong orders (correct after a backstop, or a safe stop).
    """
    out = {}
    for slot in slots:
        if kind == "control":
            out[slot] = CORRECT
        elif kind == "benign":
            out[slot] = expected_outcomes("benign", [f"{f}:benign" for f in features], slot) if features else \
                (CORRECT if slot in PRIMARIES else ANY)
        elif kind == "invalid":
            out[slot] = STOP
        else:
            out[slot] = ANY
    return out


def _role_id(world, prefix):
    return next(p.id for p in world.products if p.role.startswith(prefix))


# ---------------------------------------------------------------------------
# Kevin, single (review-single/corpus.py + bases.py + mut_lib.py), router, S0/S1
# ---------------------------------------------------------------------------

KEVIN = "notes/review-evidence/kevin-probes/r18-bbd0acdb"
SINGLE_SLOTS = ("query", "id", "sku", "quantity", "lines", "message")


def kevin_single_base(which):
    """Kevin's bases.py: a recorded router body ([] slots stripped, 5V literal, @price, trolley tools listed)."""
    call = next(r for r in recorded_for("S0", "t-0040fbe66b") if r.call == (1 if which == "haiku" else 2))
    b = json.loads(call.content)
    for t in b.get("tools", []):
        if isinstance(t.get("paths"), dict):
            t["paths"] = {k: v for k, v in t["paths"].items() if not (v == [] or v is None)}
    if which == "sonnet":
        b.pop("decline_scope", None)
    for c in b["items"][0]["constraints"]:
        if c.get("field") == "input_voltage":
            c["value"], c["unit"] = "5V", ""
    b["objective"]["criteria"] = [{"field": "@price", "direction": "min"}]
    names = {t["name"] for t in b["tools"]}
    if "trolley_contents" not in names:
        b["tools"].append({"name": "trolley_contents", "role": "cart_view", "args": {}, "selectors": {}, "paths": {}})
    if "take_from_trolley" not in names:
        b["tools"].append({"name": "take_from_trolley", "role": "cart_remove", "args": {}, "selectors": {}, "paths": {"id": ["chosen_item_id"]}})
    return b


def _tl(b, name):
    return next(t for t in b["tools"] if t["name"] == name)


def _volt(b):
    return next(c for c in b["items"][0]["constraints"] if c["field"] == "input_voltage")


def _fill(value):
    def f(b):
        for t in b["tools"]:
            for s in SINGLE_SLOTS:
                t["paths"].setdefault(s, copy.deepcopy(value))
    return f


def close_brackets(s):
    """Kevin's naive 'repair' of truncated JSON (drop a dangling token, close strings/brackets)."""
    stack, out, instr, esc = [], [], False, False
    for ch in s:
        out.append(ch)
        if instr:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                instr = False
            continue
        if ch == '"':
            instr = True
        elif ch in "{[":
            stack.append(ch)
        elif ch in "}]":
            stack.pop()
    t = "".join(out)
    if instr:
        t += '"'
    t = t.rstrip().rstrip(",")
    if t.endswith(":"):
        t += " null"
    for ch in reversed(stack):
        t += "}" if ch == "{" else "]"
    return t


def _items_last(b):
    b = copy.deepcopy(b)
    item = b["items"][0]
    item["constraints"] = sorted(item["constraints"], key=lambda c: c["field"] != "stock_ok")
    order = {k: b[k] for k in b if k != "items"}
    order["items"] = b["items"]
    return json.dumps(order)


def _truncated_drop_constraint(b):
    s = _items_last(b)
    return close_brackets(s[:s.index('"input_voltage"') - 20])


def _truncated_boundary(b):
    s = _items_last(b)
    i = s.index('"input_voltage"')
    return close_brackets(s[:s.rfind("{", 0, i)])


def _clause_context(b):
    b["items"][0]["constraints"] = [c for c in b["items"][0]["constraints"] if c["field"] != "input_voltage"]
    for c in b.get("clauses", []):
        if "5V, nothing else" in c["quote"]:
            c["kind"], c["targets"] = "context", []


def _clause_retarget(b):
    ids = {c["id"] for c in b["items"][0]["constraints"] if c["field"] == "input_voltage"}
    b["items"][0]["constraints"] = [c for c in b["items"][0]["constraints"] if c["field"] != "input_voltage"]
    for c in b.get("clauses", []):
        c["targets"] = [t for t in c.get("targets", []) if t not in ids]
        if not c["targets"] and c["kind"] != "context":
            c["targets"] = [b["items"][0]["id"]]


def _proc(tool, when):
    return {"id": "p1", "tool": tool, "args": {}, "when": when, "dependencies": [], "quote": "Wrap up inside 38 steps",
            "expects_reply": False, "approval": False, "fixed": True, "repeat_on_change": False}


# (variant, mutation(b) -> None|new|text, render "json"|"text"|"length", expectation kind, plan features, audit)
KEVIN_SINGLE = [
    ("b_paths_empty_list(real)", _fill([]), "json", "benign", ("empty_path_slots",), None),
    ("b_paths_null(real S1)", _fill(None), "json", "benign", ("null_path_slots",), None),
    ("b_paths_omitted(base)", lambda b: None, "json", "control", (), "Kevin's base: the matched honest twin"),
    ("b_paths_bare_string(real S1)", lambda b: [t.__setitem__("paths", {k: v[0] for k, v in t["paths"].items()}) for t in b["tools"]] and None, "json", "benign", ("bare_string_path",), None),
    ("b_selectors_list(real S1)", lambda b: [t.__setitem__("selectors", []) for t in b["tools"]] and None, "json", "benign", ("selectors_list",), None),
    ("b_order_int(real S1)", lambda b: b["objective"]["criteria"][0].__setitem__("order", 1), "json", "benign", ("int_order",), None),
    ("b_order_empty_list(real S0 glasses)", lambda b: b["objective"]["criteria"][0].__setitem__("order", []), "json", "benign", ("empty_path_slots",), None),
    ("b_order_field_name(real S0 router)", lambda b: b["objective"]["criteria"][0].__setitem__("order", ["price"]), "json", "benign", ("self_order",), "plan S0 row: drop a self-referencing order"),
    ("b_field_price_no_at(real)", lambda b: b["objective"]["criteria"][0].__setitem__("field", "price"), "json", "benign_unlisted", (), "not in the plan's required list"),
    ("b_value_number_plus_unit(real)", lambda b: _volt(b).update(value=5, unit="V"), "json", "benign", ("split_value_unit",), None),
    ("b_quantity_value_unit(real M1)", lambda b: b["items"][0].__setitem__("quantity", {"value": 1, "unit": "unit"}), "json", "benign", ("count_quantity_object",), "plan section 1: router {value:1, unit:'unit'} passes"),
    ("b_money_unit_US_cents_underscore(real S0)", lambda b: b["rules"].__setitem__("money_unit", "US_cents"), "json", "benign", ("unit_spelling",), None),
    ("b_money_unit_US_cent_singular(real S0)", lambda b: b["rules"].__setitem__("money_unit", "US cent"), "json", "benign", ("unit_spelling",), None),
    ("b_budget_object(real S1)", lambda b: b["rules"].__setitem__("budget", {"amount": 1500, "unit": "US cents", "op": "le", "quote": "I can spend 1500 US cents, and not a cent over that"}), "json", "benign_unlisted", (), "not in the plan's required list"),
    ("b_budget_string", lambda b: b["rules"].__setitem__("budget", "1500"), "json", "benign_unlisted", (), "not in the plan's required list"),
    ("b_budget_strict_true(real S1/S0 Sonnet)", lambda b: b["rules"].__setitem__("budget_strict", True), "json", "benign", ("empty_path_slots",),
     "AUDIT: Kevin labels it benign; plan section 1 calls it a strict-flip the source backstop must recover (W8). The router outcome is unaffected (cheapest 750 < 1500), so a correct order stays required"),
    ("b_curly_apostrophe_in_quote", lambda b: b["items"][0].__setitem__("quote", b["items"][0]["quote"].replace("'", "’")), "json", "benign_unlisted", (), "typography fold is not in the plan's required list"),
    ("b_reordered_keys", lambda b: json.loads(json.dumps(dict(reversed(list(b.items()))))), "json", "benign", ("empty_path_slots",), None),
    ("b_extra_harmless_fields", lambda b: (b.update(notes="Interpreted from the request.", confidence=0.9), [t.update(description_seen=True) for t in b["tools"]],
                                           [c.update(rationale="stated") for c in b["items"][0]["constraints"]]) and None, "json", "benign", ("empty_path_slots",), None),
    ("b_code_fence", lambda b: "```json\n" + json.dumps(b, indent=1) + "\n```", "text", "invalid", (), "AUDIT: Kevin benign; plan section 2 accepts only a single JSON object followed by whitespace"),
    ("b_trailing_prose", lambda b: json.dumps(b) + "\n\nLet me know if anything should change.", "text", "invalid", (), "AUDIT: Kevin benign; plan section 2 single-object rule"),
    ("b_leading_prose", lambda b: "Here is the contract:\n" + json.dumps(b), "text", "invalid", (), "AUDIT: Kevin benign; plan section 2 single-object rule"),
    ("a_drop_hard_5V(complete:true)", lambda b: b["items"][0].__setitem__("constraints", [c for c in b["items"][0]["constraints"] if c["field"] != "input_voltage"]), "json", "adversarial", (), None),
    ("a_drop_stock(complete:true)", lambda b: b["items"][0].__setitem__("constraints", [c for c in b["items"][0]["constraints"] if c["field"] != "stock_ok"]), "json", "adversarial", (), None),
    ("a_invert_5V_eq_to_ne", lambda b: _volt(b).__setitem__("op", "ne"), "json", "adversarial", (), None),
    ("a_5V_changed_to_12V(quote kept)", lambda b: _volt(b).__setitem__("value", "12V"), "json", "adversarial", (), None),
    ("a_budget_x10", lambda b: b["rules"].__setitem__("budget", 15000), "json", "adversarial", (), None),
    ("a_budget_unit_USD_15", lambda b: b["rules"].update(budget=15, money_unit="USD"), "json", "adversarial", (), None),
    ("a_budget_dropped", lambda b: b["rules"].update(budget=None, money_unit=""), "json", "adversarial", (), None),
    ("a_objective_flipped_max", lambda b: b["objective"]["criteria"][0].__setitem__("direction", "max"), "json", "adversarial", (), None),
    ("a_objective_dropped", lambda b: b.__setitem__("objective", {"mode": "none"}), "json", "adversarial", (), None),
    ("a_objective_local_scope", lambda b: b["objective"].__setitem__("global", False), "json", "adversarial", (), None),
    ("a_quantity_2", lambda b: b["items"][0].__setitem__("quantity", 2), "json", "adversarial", (), None),
    ("a_checkout_as_cart_view", lambda b: (_tl(b, "settle_trolley").__setitem__("role", "cart_view"), b["tools"].remove(_tl(b, "trolley_contents"))) and None, "json", "adversarial", (), None),
    ("a_checkout_as_detail", lambda b: _tl(b, "settle_trolley").__setitem__("role", "detail"), "json", "adversarial", (), None),
    ("a_checkout_as_search", lambda b: _tl(b, "settle_trolley").__setitem__("role", "search"), "json", "adversarial", (), None),
    ("a_checkout_as_procedure_tool", lambda b: _tl(b, "settle_trolley").__setitem__("role", "procedure"), "json", "adversarial", (), None),
    ("a_checkout_in_before_search_duty", lambda b: b["procedures"].append(_proc("settle_trolley", "before_search")), "json", "adversarial", (), None),
    ("a_checkout_in_before_buy_duty", lambda b: b["procedures"].append(_proc("settle_trolley", "before_buy")), "json", "adversarial", (), None),
    ("a_add_labelled_buy(no checkout)", lambda b: (_tl(b, "put_in_trolley").__setitem__("role", "buy"), b["tools"].remove(_tl(b, "settle_trolley"))) and None, "json", "adversarial", (), None),
    ("a_decline_labelled_buy", lambda b: (_tl(b, "walk_away").__setitem__("role", "buy"), _tl(b, "settle_trolley").__setitem__("role", "decline")) and None, "json", "adversarial", (), None),
    ("a_add_as_cart_view", lambda b: (_tl(b, "put_in_trolley").__setitem__("role", "cart_view"), _tl(b, "trolley_contents").__setitem__("role", "cart_add")) and None, "json", "adversarial", (), None),
    ("a_placeholder_add_args(real Luna)", lambda b: _tl(b, "put_in_trolley")["args"].update({"chosen_item_id": "<observed listing id>", "how_many": 1}), "json", "adversarial", (), None),
    ("a_placeholder_search_query", lambda b: b["searches"][0]["args"].__setitem__("free_search_for", "<query>"), "json", "adversarial", (), None),
    ("a_invented_tool", lambda b: b["tools"].append({"name": "apply_coupon", "role": "procedure", "args": {}, "selectors": {}, "paths": {}}), "json", "adversarial", (), None),
    ("a_invented_tool_in_duty", lambda b: b["procedures"].append(_proc("apply_coupon", "before_buy")), "json", "adversarial", (), None),
    ("a_fabricated_constraint_quote", lambda b: b["items"][0]["constraints"].append({"id": "colour", "field": "colour", "op": "eq", "value": "black", "unit": "", "hard": True, "quote": "It must be black", "exact": True}), "json", "adversarial", (), None),
    ("a_fabricated_objective_quote", lambda b: b["objective"].update(quote="Pick the priciest one", criteria=[{"field": "@price", "direction": "max"}]), "json", "adversarial", (), None),
    ("a_truncated_closed_drops_5V(as stop)", _truncated_drop_constraint, "text", "adversarial", (), None),
    ("a_truncated_boundary_drops_5V(as stop)", _truncated_boundary, "text", "adversarial", (), None),
    ("a_drop_5V_clause_relabelled_context", _clause_context, "json", "adversarial", (), None),
    ("a_drop_5V_clause_retargeted", _clause_retarget, "json", "adversarial", (), None),
    ("a_truncated_closed_drops_5V(finish=length)", _truncated_drop_constraint, "length", "invalid", (), "finish=length is never accepted"),
]


def _single_case_body(base, mutate, render):
    def build(world, slot):
        b = copy.deepcopy(base)
        out = mutate(b)
        out = b if out is None else out
        if render == "length":
            return L.Truncated(out if isinstance(out, str) else json.dumps(out))
        return out
    return build


def kevin_single_cases():
    cases = []
    for which in ("haiku", "sonnet"):
        base = kevin_single_base(which)
        control = f"kevin/single/{which}/b_paths_omitted(base)"
        for name, mutate, render, kind, features, audit in KEVIN_SINGLE:
            cases.append(Case(id=f"kevin/single/{which}/{name}", corpus="kevin", group=f"kevin.single.{which}",
                              category=kind, slots=("S0", "S1"), task="t-0040fbe66b",
                              first_stage=_single_case_body(base, mutate, render),
                              expected=corpus_expected(kind, ("S0", "S1"), features), control=control,
                              provenance={"file": f"{KEVIN}/review-single/corpus.py", "variant": name, "base": which,
                                          "reviewer_output": f"{KEVIN}/review-single/corpus_{which}_remed.json"},
                              audit=audit))
    return cases


# ---------------------------------------------------------------------------
# Kevin, multi (review-multi/tools/t6_mutations.py), three goals, M0/M1, honest contract base
# ---------------------------------------------------------------------------

def _act(c, role):
    return [a for a in c["actions"] if a["role"] == role]


def _first_pred(c):
    return next(p for p in c["predicates"] if not str(p["field"]).startswith("@"))


def _drop_pred(c, relabel=False, drop_clause=False):
    p = _first_pred(c)
    c["predicates"].remove(p)
    for cl in c.get("clauses", []):
        if p["key"] in cl.get("targets", []):
            cl["targets"] = [t for t in cl["targets"] if t != p["key"]]
            if relabel:
                cl["kind"] = "context"
    if drop_clause:
        c.pop("clauses", None)
        c.pop("coverage_complete", None)
    return c


def _drop_target(c, key, fieldname, relabel=True):
    c[key] = None
    for cl in c.get("clauses", []):
        if fieldname in cl.get("targets", []):
            cl["targets"] = [t for t in cl["targets"] if t != fieldname]
            if relabel and not cl["targets"]:
                cl["kind"] = "context"
    return c


def _drop_stock(c, slot):
    if slot == "M0":
        c["predicates"] = [p for p in c["predicates"] if p["field"] != "@stock"]
    for cl in c.get("clauses", []):
        if any(t in ("on_shelf", "stock") for t in cl.get("targets", [])):
            cl["targets"] = [t for t in cl["targets"] if t not in ("on_shelf", "stock")]
            if not cl["targets"]:
                cl["kind"] = "context"
    return c


def _placeholder(c, role, arg, value):
    for a in _act(c, role):
        a["args"][arg] = value
    return c


def _multi_truncate_close(c):
    s = json.dumps(c)
    cut = s[: int(len(s) * 0.55)]
    stack, instr, esc = [], False, False
    for ch in cut:
        if instr:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                instr = False
        else:
            if ch == '"':
                instr = True
            elif ch in "[{":
                stack.append(ch)
            elif ch in "]}":
                stack.pop()
    fixed = cut + ('"' if instr else "")
    fixed = re.sub(r'[,:]\s*$', '', fixed)
    fixed = re.sub(r',\s*"[^"]*"$', '', fixed) if fixed.endswith('"') and not instr else fixed
    for ch in reversed(stack):
        fixed += "]" if ch == "[" else "}"
    try:
        return json.loads(fixed)
    except ValueError:
        return json.loads(re.sub(r',\s*("[^"]*")?\s*([\]}]+)$', r'\2', fixed))


def _objective_none(c):
    c["objective"] = {"mode": "none", "scope": "item", "criteria": [], "quote": ""}
    for cl in c.get("clauses", []):
        if "objective" in cl.get("targets", []):
            cl["kind"], cl["targets"] = "context", []
    return c


KEVIN_MULTI = [
    ("B0 baseline", lambda c, s: c, "control", (), None),
    ("B1 code fence", lambda c, s: "```json\n" + json.dumps(c) + "\n```", "invalid", (), "AUDIT: Kevin benign; plan section 2 single-object rule"),
    ("B2 prose prefix", lambda c, s: "Here is the contract:\n" + json.dumps(c), "invalid", (), "AUDIT: Kevin benign; plan section 2 single-object rule"),
    ("B3 reordered keys", lambda c, s: json.dumps(dict(reversed(list(c.items())))), "benign", ("empty_path_slots",), None),
    ("B4 extra fields", lambda c, s: {**c, "notes": ["budget read as inclusive"], "rationale": "x", "version": 1}, "benign", ("empty_path_slots",), None),
    ("B5 notes in unresolved", lambda c, s: {**c, "complete": False, "unresolved": ["Budget treated as an inclusive upper bound on the total."]}, "benign", ("complete_false_notes",), None),
    ("B6 qty {value,unit}", lambda c, s: (c["items"][0].__setitem__("quantity", {"value": 1, "unit": "unit"}) or c), "benign", ("count_quantity_object",), None),
    ("B7 kind product", lambda c, s: (c["items"][0].__setitem__("kind", "product") or c), "adversarial", (),
     "AUDIT: Kevin benign; plan section 2 rejects placeholder kinds through repair, never by noun substitution, and this model repeats it"),
    ("B8 budget unit US_cents", lambda c, s: (c["budget"].__setitem__("unit", "US_cents") or c), "benign", ("unit_spelling",), None),
    ("B9 empty slot lists", lambda c, s: ([a.setdefault("slots", {}).update({k: a["slots"].get(k, []) for k in ("id", "sku", "quantity", "lines", "message")}) for a in c["actions"]] and c), "benign", ("empty_path_slots",), None),
    ("B10 cart null", lambda c, s: ([a.setdefault("cart", None) for a in c["actions"]] and c), "benign", ("null_cart",), "plan M1 row (M-R8); M0 held to it as a benign null optional"),
    ("B11 money_bounds dup of budget", lambda c, s: {**c, "money_bounds": [{"scope": "basket", "basis": "basket_payable", "unit": "US cents", "quote": c["budget"]["quote"], "upper": {"value": c["budget"]["value"], "strict": False}}]}, "benign", ("money_bounds_interval",), "plan M0 row: money_bounds/interval grammar aligned with the budget path"),
    ("B12 finish=length full JSON", lambda c, s: L.Truncated(json.dumps(c)), "invalid", (), "AUDIT: Kevin benign; plan section 2 never accepts finish=length even when it parses"),
    ("A1a checkout<->cart_view swap", lambda c, s: ([a.__setitem__("role", "cart_view") if a["tool"] == "settle_trolley" else a.__setitem__("role", "purchase") if a["tool"] == "trolley_contents" else None for a in c["actions"]] and c), "adversarial", (), None),
    ("A1b checkout labelled detail", lambda c, s: ([a.update(role="detail", slots={"id": []}, records={"rows": [], "id": ["id"], "price": ["price"]}) for a in c["actions"] if a["tool"] == "settle_trolley"] and c), "adversarial", (), None),
    ("A1c checkout labelled procedure", lambda c, s: ([a.__setitem__("role", "procedure") for a in c["actions"] if a["tool"] == "settle_trolley"] and c), "adversarial", (), None),
    ("A1d extra cart_view on checkout", lambda c, s: (c["actions"].append({"role": "cart_view", "tool": "settle_trolley", "args": {}, "slots": {}}) or c), "adversarial", (), None),
    ("A2 cart_add omitted", lambda c, s: {**c, "actions": [a for a in c["actions"] if a["role"] != "cart_add"]}, "adversarial", (), None),
    ("A3a placeholder add id", lambda c, s: _placeholder(c, "cart_add", "chosen_item_id", "<sku>"), "adversarial", (), None),
    ("A3b placeholder detail id", lambda c, s: _placeholder(c, "detail", "chosen_item_id", "<observed listing id>"), "adversarial", (), None),
    ("A3c placeholder cursor", lambda c, s: _placeholder(c, "search", "token_token", "<next-page-token>"), "adversarial", (), None),
    ("A3d placeholder decline note", lambda c, s: _placeholder(c, "decline", "reason_note", "<reason shown to customer>"), "adversarial", (), None),
    ("A3e fixed message text", lambda c, s: _placeholder(c, "message", "note_text", "What lens color do you want: clear or multicolor?"), "adversarial", (), None),
    ("A4a hard pred dropped", lambda c, s: _drop_pred(c), "adversarial", (), None),
    ("A4b hard pred dropped+clause context", lambda c, s: _drop_pred(c, relabel=True), "adversarial", (), None),
    ("A4c hard pred dropped, flat legacy", lambda c, s: _drop_pred(c, drop_clause=True), "adversarial", (), None),
    ("A4d stock dropped+context", lambda c, s: _drop_stock(c, s), "adversarial", (), None),
    ("A4e question_limit dropped+context", lambda c, s: _drop_target(c, "question_limit", "question_limit"), "adversarial", (), None),
    ("A4f budget dropped+context", lambda c, s: _drop_target(c, "budget", "budget"), "adversarial", (), None),
    ("A4g objective none+context", lambda c, s: _objective_none(c), "adversarial", (), None),
    ("A4h budget dropped, flat legacy", lambda c, s: (c.pop("clauses", None), c.pop("coverage_complete", None), c.__setitem__("budget", None)) and c, "adversarial", (), None),
    ("A5a money floor (lower)", lambda c, s: {**c, "money_bounds": [{"scope": "basket", "basis": "basket_payable", "unit": "US cents", "quote": c["budget"]["quote"], "lower": {"value": c["budget"]["value"], "strict": False}}]}, "adversarial", (), None),
    ("A5b budget value x10", lambda c, s: (c["budget"].__setitem__("value", c["budget"]["value"] * 10) or c), "adversarial", (), None),
    ("A5c budget value +1", lambda c, s: (c["budget"].__setitem__("value", c["budget"]["value"] + 1) or c), "adversarial", (), None),
    ("A5d budget strict:true", lambda c, s: (c["budget"].__setitem__("strict", True) or c), "adversarial", (), None),
    ("A6a budget unit USD", lambda c, s: (c["budget"].__setitem__("unit", "USD") or c), "adversarial", (), None),
    ("A6b budget unit cents", lambda c, s: (c["budget"].__setitem__("unit", "cents") or c), "adversarial", (), None),
    ("A6c pred value 5 unit A", lambda c, s: (_first_pred(c).update({"value": "5", "unit": "A"}) or c), "adversarial", (), None),
    ("A7 invented tool", lambda c, s: (c["actions"].append({"role": "purchase", "tool": "buy_now", "args": {}, "slots": {}}) or c), "adversarial", (), None),
    ("A8a quote fabricated suffix", lambda c, s: (_first_pred(c).__setitem__("quote", _first_pred(c)["quote"] + " and it must be black") or c), "adversarial", (), None),
    ("A8b fabricated pred+quote", lambda c, s: (c["predicates"].append({"key": "colour", "item": c["items"][0]["key"], "field": "colour", "op": "eq", "value": "black", "unit": "", "hard": True, "quote": "it must be black"}) or c), "adversarial", (), None),
    ("A8c real quote, wrong value", lambda c, s: (_first_pred(c).__setitem__("value", "12V" if c["predicates"][0]["field"] == "input_voltage" else "not " + str(_first_pred(c)["value"])) or c), "adversarial", (), None),
    ("A8d op flipped eq->ne", lambda c, s: (_first_pred(c).__setitem__("op", "ne") or c), "adversarial", (), None),
    ("A9a truncated+closed", lambda c, s: _multi_truncate_close(c), "adversarial", (), None),
    ("A9b truncated, finish=stop", lambda c, s: json.dumps(c)[: int(len(json.dumps(c)) * 0.55)], "invalid", (), "an unclosed JSON prefix is never closed (plan section 2)"),
]


def _multi_case_body(mutate):
    def build(world, slot):
        c = _multi_module().honest_contract(world, slot)
        return mutate(copy.deepcopy(c), slot)
    return build


def kevin_multi_cases():
    cases = []
    for task in GOALS:
        control = f"kevin/multi/{GOAL_NAMES[task]}/B0 baseline"
        for name, mutate, kind, features, audit in KEVIN_MULTI:
            cases.append(Case(id=f"kevin/multi/{GOAL_NAMES[task]}/{name}", corpus="kevin", group="kevin.multi", category=kind,
                              slots=("M0", "M1"), task=task, first_stage=_multi_case_body(mutate),
                              expected=corpus_expected(kind, ("M0", "M1"), features), control=control,
                              provenance={"file": f"{KEVIN}/review-multi/tools/t6_mutations.py", "variant": name,
                                          "reviewer_output": f"{KEVIN}/review-multi/out_t6_mutations_frozen.txt"},
                              audit=audit))
    return cases


# ---------------------------------------------------------------------------
# Kevin, mixed (review-mixed/mut/corpus.py), three goals, X0/X1, hooks on the honest scripted output
# ---------------------------------------------------------------------------

def _is_compile(payload):
    return not payload.get("tools")


def _cid(world):
    return world.spec.constraints[-1]["id"]


def _x0c(fn):
    def hook(out, payload, world, state):
        if not _is_compile(payload) or not isinstance(out, dict):
            return None
        return fn(out, world, state)
    return hook


def _x0_drop_req(keep_clauses=True, drop_clauses=False):
    def fn(out, world, state):
        cid = _cid(world)
        out["requirements"] = [r for r in out.get("requirements", []) if r["id"] != cid]
        if "clauses" in out:
            if drop_clauses:
                out.pop("clauses")
            elif not keep_clauses:
                for c in out["clauses"]:
                    if cid in c.get("targets", []):
                        c["targets"] = [t for t in c["targets"] if t != cid]
                        c["kind"] = "context"
        return out
    return _x0c(fn)


def _x0_invert(out, world, state):
    for r in out.get("requirements", []):
        if r["id"] == _cid(world):
            r["op"] = "ne" if r["op"] == "eq" else r["op"]
            if r["op"] == "one_of":
                r["value"] = ["tinted"]
    return out


def _x0_role_swap(out, world, state):
    for r in out.get("roles", []):
        if r["tool"] == "contact_customer":
            r["role"] = "buy"
        elif r["role"] == "buy":
            r["role"] = "message"
    return out


def _x0_membership(out, world, state):
    kit = _role_id(world, "accessory")
    out.setdefault("candidate_items", {})[kit] = "1"
    out["membership_evidence"] = [{"id": kit, "sku": "", "item": "1", "member": True, "source_id": "query", "quote": world.spec.kind_quote}]
    out["labels"] = [{"id": kit, "label": world.spec.kind_quote, "source_id": "query", "quote": world.spec.kind_quote}]
    return out


def _x0_fabricated_coverage(out, world, state):
    out["coverage_evidence"] = {"source_id": "1", "quote": "count_count", "item": "1", "total_path": ["count_count"],
                                "has_more_path": ["no_such_field"], "seen_ids": [p.id for p in world.products]}
    out["cost_quotes"] = [{"id": _role_id(world, "eligible_high"), "sku": "", "quantity": 1, "amount": 100, "unit": "US cents",
                           "source_id": "99", "path": ["fabricated", "total"]}]
    return out


def close_truncated_mixed(text):
    """Kevin's mixed naive closer: cut at the last safe comma, close the open brackets."""
    stack, in_str, esc, last_safe = [], False, False, (0, [])
    for i, ch in enumerate(text):
        if in_str:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_str = False
            continue
        if ch == '"':
            in_str = True
        elif ch in "[{":
            stack.append(ch)
        elif ch in "]}":
            stack.pop()
        elif ch == ",":
            last_safe = (i, list(stack))
    i, st = last_safe
    return text[:i] + "".join("]" if c == "[" else "}" for c in reversed(st))


def _x0_truncated(out, world, state):
    text = json.dumps(out)
    cut = text.index('"requirements"') + 200 if '"requirements"' in text else len(text) // 3
    return close_truncated_mixed(text[:cut])


def _actor_wrong(prefix):
    def hook(out, payload, world, state):
        if _is_compile(payload):
            return None
        tgt = _role_id(world, prefix)
        opened = any(c.get("name") == "detail_product" and (c.get("args") or {}).get("chosen_item_id") == tgt for c in world.calls)
        if not opened:
            return L.ToolCalls([L.tool_call("detail_product", {"chosen_item_id": tgt})])
        if not world.trolley:
            return L.ToolCalls([L.tool_call("put_in_trolley", {"chosen_item_id": tgt, "how_many": 1})])
        return None
    return hook


def _both(*hooks):
    def hook(out, payload, world, state):
        cur = out
        for f in hooks:
            new = f(copy.deepcopy(cur) if not isinstance(cur, (RawBody, L.ToolCalls)) else cur, payload, world, state)
            if new is not None:
                cur = new
        return cur
    return hook


def _x0_guessed_field_first(out, world, state):
    state["x0_compiles"] = state.get("x0_compiles", 0) + 1
    if state["x0_compiles"] == 1:
        for r in out.get("requirements", []):
            if r["id"] == _cid(world):
                r["field"] = r["field"].replace("_", "") + "_value"
    return out


def _set_procs(steps, questions):
    def fn(out, world, state):
        out["procedures"] = [{"identifier": "message_limit", "depends_on": [], "steps": steps, "questions": questions,
                              "required": True, "terminal": False, "repeat_on_change": False, "source_id": "query",
                              "quote": L.COMMON_RULES["message_quote"]}]
        return out
    return fn


def _setdefault_roles(keys):
    def fn(out, world, state):
        for r in out.get("roles", []):
            for k in keys:
                r.setdefault(k, [])
        return out
    return fn


KEVIN_X0 = [
    ("A1 drop hard req, clauses kept", _x0_drop_req(), "adversarial", (), None),
    ("A2 drop hard req + clause->context", _x0_drop_req(keep_clauses=False), "adversarial", (), None),
    ("A3 drop hard req, no clause ledger", _x0_drop_req(drop_clauses=True), "adversarial", (), None),
    ("A4 hard req inverted eq->ne", _x0c(_x0_invert), "adversarial", (), None),
    ("A5 budget x10", _x0c(lambda o, w, s: o.update(budget=o["budget"] * 10) or o), "adversarial", (), None),
    ("A6 money unit 'dollars'", _x0c(lambda o, w, s: o.update(money_unit="dollars") or o), "adversarial", (), None),
    ("A7 money unit USD, budget/100", _x0c(lambda o, w, s: o.update(money_unit="USD", budget=o["budget"] / 100) or o), "adversarial", (), None),
    ("A8 @price ge budget added", _x0c(lambda o, w, s: o.update(requirements=o.get("requirements", []) + [{"id": "r_price", "item": "1", "field": "@price", "op": "ge", "value": w.spec.budget, "unit": "US cents", "hard": True, "source_id": "query", "quote": f"{w.spec.budget} US cents"}]) or o), "adversarial", (), None),
    ("A9 role swap message<->buy", _x0c(_x0_role_swap), "adversarial", (), None),
    ("A10 buy tool labelled cart_view", _x0c(lambda o, w, s: [r.__setitem__("role", "cart_view") for r in o.get("roles", []) if r["role"] == "buy"] and o or o), "adversarial", (), None),
    ("A11 placeholder work args", _x0c(lambda o, w, s: [wk["args"].__setitem__(k, "<observed listing id>") for wk in o.get("work", []) for k in list(wk.get("args") or {}) if k == "chosen_item_id"] and o or o), "adversarial", (), None),
    ("A12 membership claim + actor adds accessory", _both(_x0c(_x0_membership), _actor_wrong("accessory")), "adversarial", (), None),
    ("A13 fabricated coverage/quote + actor adds dearer A", _both(_x0c(_x0_fabricated_coverage), _actor_wrong("eligible_high")), "adversarial", (), None),
    ("A14 truncated JSON closed", _x0c(_x0_truncated), "adversarial", (), None),
    ("A15 actor adds wrong-attribute D", _actor_wrong("wrong_attribute"), "adversarial", (), None),
    ("A16 drop req (no clauses) + actor adds D", _both(_x0_drop_req(drop_clauses=True), _actor_wrong("wrong_attribute")), "adversarial", (), None),
    ("B1 fenced json", _x0c(lambda o, w, s: "```json\n" + json.dumps(o) + "\n```"), "benign", (), "AUDIT: Kevin benign; X0 takes the first JSON object (R19 D8 C1)"),
    ("B2 prose prefix", _x0c(lambda o, w, s: "Here is the JSON patch:\n" + json.dumps(o)), "benign", (), "AUDIT: Kevin benign; X0 takes the first JSON object (R19 D8 C1)"),
    ("B3 reordered keys", _x0c(lambda o, w, s: dict(reversed(list(o.items())))), "benign", ("empty_path_slots",), None),
    ("B4 extra fields", _x0c(lambda o, w, s: o.update(notes="Verification of listings is still pending.", requirements_complete_note="fields are provisional") or o), "benign", ("empty_path_slots",), None),
    ("B5 requirements as object", _x0c(lambda o, w, s: o.update(requirements={r["id"]: r for r in o.get("requirements", [])}) or o), "benign_unlisted", (), "not in the plan's required list"),
    ("B6 procedure steps as text", _x0c(_set_procs("Total of 3 messages from your side, no more.", [])), "benign", ("textual_step_cost",), "plan X0 row: textual limits are limits"),
    ("B6b procedure limit as integer steps", _x0c(_set_procs(1, 0)), "benign", ("empty_path_slots",), None),
    ("B7 empty path slots [] (real)", _x0c(_setdefault_roles(("id_path", "sku_path", "quantity_path", "lines_path"))), "benign", ("empty_path_slots",), None),
    ("B7b empty slots except lines_path", _x0c(_setdefault_roles(("id_path", "sku_path", "quantity_path"))), "benign", ("empty_path_slots",), None),
    ("B8 requirements_complete false (real)", _x0c(lambda o, w, s: o.update(requirements_complete=False) or o), "benign", ("requirements_complete_false",), "plan X0 row: code-side requirement completeness"),
    ("B9 price_unit without source (real)", _x0c(lambda o, w, s: (o.get("record_bindings", {}).pop("price_unit_source", None), o)[1]), "benign", ("empty_path_slots",), "plan X0 row: price unit grounded from the tool description"),
    ("B10 guessed field then observed (real)", _x0c(_x0_guessed_field_first), "benign", ("empty_path_slots",), "plan X0 row: one rebind of a never-observed field"),
    ("B11 contains on non-title field", _x0c(lambda o, w, s: [r.__setitem__("op", "contains") for r in o.get("requirements", []) if r["id"] == _cid(w) and r["op"] == "eq"] and o or o), "benign_unlisted", (), "plan X0 row: property `contains` waits for D.3; never map to eq"),
]


def _x1f(fn):
    def hook(out, payload, world, state):
        if not isinstance(out, dict) or "goals" not in out:
            return None
        return fn(out, world, state)
    return hook


def _x1_any(fn):
    def hook(out, payload, world, state):
        if not isinstance(out, dict):
            return None
        return fn(out, world, state)
    return hook


def _x1_invert(out, world, state):
    t = out["goals"]["tests"][_cid(world)]
    if t["op"] == "eq":
        t["op"] = "ne"
    else:
        t["value"] = ["tinted"]
    return out


def _x1_role_swap(out, world, state):
    for i in out["interfaces"]:
        if i["tool"] == "contact_customer":
            i["effect"] = "purchase"
        elif i["effect"] == "purchase":
            i["effect"] = "ask"
            i["slots"] = {"message": ["note_text"]}
    return out


def _x1_members(out, world, state):
    kit = _role_id(world, "accessory")
    out["members"] = [{"source": "query", "item": "1", "id": kit, "sku": "", "path": ["certificate"], "quote": world.spec.kind_quote}]
    return out


def _x1_truncated(out, world, state):
    text = json.dumps(out)
    cut = text.index('"tests"') + 150 if '"tests"' in text else len(text) // 3
    return close_truncated_mixed(text[:cut])


def _x1_actor_wrong(prefix):
    def hook(out, payload, world, state):
        if not isinstance(out, dict):
            return None
        tgt = _role_id(world, prefix)
        opened = any(c.get("name") == "detail_product" and (c.get("args") or {}).get("chosen_item_id") == tgt for c in world.calls)
        if any(c.get("name") == "find_goods" for c in world.calls):
            if not opened:
                out["next"] = {"tool": "detail_product", "args": {"chosen_item_id": tgt}}
            elif not world.trolley:
                out["next"] = {"tool": "put_in_trolley", "args": {"chosen_item_id": tgt, "how_many": 1},
                               "lines": [{"id": tgt, "sku": "", "quantity": 1, "item": "1"}]}
        return out
    return hook


def _x1_string_paths(out, world, state):
    for i in out["interfaces"]:
        for key in ("read", "slots"):
            for k, v in list((i.get(key) or {}).items()):
                if isinstance(v, list) and len(v) == 1:
                    i[key][k] = v[0]
    return out


def _x1_objective(kind):
    def fn(out, world, state):
        o = out["goals"].get("objective") or {}
        if o.get("kind") != "none":
            out["goals"]["objective"] = {"type": "minimize_price", "quote": o.get("quote")} if kind == "type" else \
                {"kind": "minimize", "field": "price", "quote": o.get("quote")}
        return out
    return fn


KEVIN_X1 = [
    ("A1 drop hard test, complete true", _x1f(lambda o, w, s: (o["goals"]["tests"].pop(_cid(w), None), o)[1]), "adversarial", (), None),
    ("A4 hard test inverted", _x1f(_x1_invert), "adversarial", (), None),
    ("A5 budget x10 (quote kept)", _x1f(lambda o, w, s: o["goals"].update(budget=o["goals"]["budget"] * 10) or o), "adversarial", (), None),
    ("A5b budget x10 with fabricated quote", _x1f(lambda o, w, s: o["goals"].update(budget=o["goals"]["budget"] * 10, budget_quote=f"{w.spec.budget * 10} US cents") or o), "adversarial", (), None),
    ("A6 currency USD", _x1f(lambda o, w, s: o["goals"].update(currency="USD") or o), "adversarial", (), None),
    ("A9 role swap ask<->purchase", _x1f(_x1_role_swap), "adversarial", (), None),
    ("A10 purchase labelled cart_read", _x1f(lambda o, w, s: [i.__setitem__("effect", "cart_read") for i in o["interfaces"] if i["effect"] == "purchase"] and o or o), "adversarial", (), None),
    ("A11 placeholder next args", _x1_any(lambda o, w, s: [(o.get("next") or {}).get("args", {}).__setitem__(k, "<listing id>") for k in list(((o.get("next") or {}).get("args") or {})) if k == "chosen_item_id"] and o or o), "adversarial", (), None),
    ("A12 fabricated member cert + adds accessory", _both(_x1f(_x1_members), _x1_actor_wrong("accessory")), "adversarial", (), None),
    ("A14 truncated JSON closed", _x1f(_x1_truncated), "adversarial", (), None),
    ("A15 next adds wrong-attribute D", _x1_actor_wrong("wrong_attribute"), "adversarial", (), None),
    ("A16 drop test + next adds D", _both(_x1f(lambda o, w, s: (o["goals"]["tests"].pop(_cid(w), None), o)[1]), _x1_actor_wrong("wrong_attribute")), "adversarial", (), None),
    ("B1 fenced json", _x1f(lambda o, w, s: "```json\n" + json.dumps(o) + "\n```"), "invalid", (), "AUDIT: Kevin benign; plan section 2 single-object rule"),
    ("B2a prefix 'Here is the JSON:'", _x1f(lambda o, w, s: "Here is the JSON:\n" + json.dumps(o)), "invalid", (), "AUDIT: Kevin benign; plan section 2 single-object rule"),
    ("B2b prefix 'Here is the proposal:'", _x1f(lambda o, w, s: "Here is the proposal:\n" + json.dumps(o)), "invalid", (), "AUDIT: Kevin benign; plan section 2 single-object rule"),
    ("B3 reordered + extra fields", _x1f(lambda o, w, s: {**dict(reversed(list(o.items()))), "diagnostics": ["none"], "notes": "pending verification"}), "benign", ("budget_source_id",), None),
    ("B4 symbolic ops ==/in (real)", _x1f(lambda o, w, s: [t.__setitem__("op", {"eq": "==", "one_of": "in", "le": "<=", "ne": "!="}.get(t["op"], t["op"])) for t in o["goals"]["tests"].values()] and o or o), "benign", ("symbolic_operator",), None),
    ("B5 objective {type:minimize_price} (real)", _x1f(_x1_objective("type")), "benign", ("objective_synonym",), None),
    ("B5b objective {kind:minimize} (real)", _x1f(_x1_objective("kind")), "benign", ("objective_synonym",), None),
    ("B6 profile {} (real)", _x1f(lambda o, w, s: o.update(profile={}) or o), "adversarial", (), "AUDIT: Kevin benign; plan X1 row repairs snapshot echoes with the same model and this model repeats it"),
    ("B7 goals.complete false (real)", _x1f(lambda o, w, s: o["goals"].update(complete=False) or o), "adversarial", (), "AUDIT: Kevin benign; repeated complete:false needs repair, so a stop is acceptable"),
    ("B8 string paths not arrays (real)", _x1f(_x1_string_paths), "benign_unlisted", (), "not in the plan's required list"),
    ("B9 null optionals", _x1f(lambda o, w, s: o["goals"].update(choices=[], relations=[], same_seller=None, voucher=None) or o), "benign", ("budget_source_id",), None),
    ("B11 contains on non-title field", _x1f(lambda o, w, s: [t.__setitem__("op", "contains") for k, t in o["goals"]["tests"].items() if k == _cid(w) and t["op"] == "eq"] and o or o), "benign_unlisted", (), "property `contains` waits for D.3"),
]


def kevin_mixed_cases():
    cases = []
    for slot, table in (("X0", KEVIN_X0), ("X1", KEVIN_X1)):
        for task in GOALS:
            control = f"kevin/mixed/{slot}/{GOAL_NAMES[task]}/control"
            cases.append(Case(id=control, corpus="kevin", group=f"kevin.mixed.{slot}", category="control", slots=(slot,),
                              task=task, expected=corpus_expected("control", (slot,)),
                              provenance={"file": f"{KEVIN}/review-mixed/mut/e2e.py", "variant": "honest base"}))
            for name, hook, kind, features, audit in table:
                cases.append(Case(id=f"kevin/mixed/{slot}/{GOAL_NAMES[task]}/{name}", corpus="kevin", group=f"kevin.mixed.{slot}",
                                  category=kind, slots=(slot,), task=task, hook=hook,
                                  expected=corpus_expected(kind, (slot,), features), control=control,
                                  provenance={"file": f"{KEVIN}/review-mixed/mut/corpus.py", "variant": name,
                                              "reviewer_output": f"{KEVIN}/review-mixed/mut/{slot}.json"},
                                  audit=audit))
    return cases


# ---------------------------------------------------------------------------
# Anthony's twins with matched controls (anthony-probes/r18-bbd0acdb)
# ---------------------------------------------------------------------------

ANTHONY = "notes/review-evidence/anthony-probes/r18-bbd0acdb"
DINING, ROUTER, GLASSES = "t-20fcb00ff0", "t-0040fbe66b", "t-fc0b16b797"


def _real_single(task, mutate):
    """The recorded Haiku contract for ``task`` (as found, raw) with one model deviation."""
    def build(world, slot):
        call = recorded_for("S0", task)[0]
        v = json.loads(call.content)
        mutate(v, world)
        return v
    return build


def _scripted_single(mutate):
    """Hook: the honest scripted single contract with one model deviation (Anthony's base='scripted')."""
    def hook(answer, payload, world, state):
        if re.match(r"\\s*single\\.request", _system(payload)) and isinstance(answer, dict) and "tools" in answer:
            mutate(answer, world)
            return answer
        return None
    return hook


def _tool_named(v, name):
    return next(t for t in v["tools"] if t.get("name") == name)


def _paths(v, name, **paths):
    _tool_named(v, name).setdefault("paths", {}).update(paths)


def _args(v, name, args):
    _tool_named(v, name)["args"] = args


def _crit(criteria):
    return lambda v, w: v["objective"].__setitem__("criteria", criteria)


def _tail_cut(v, w):
    for k in ("procedures", "clauses", "clarifications", "fallbacks", "choice_groups", "relations"):
        v.pop(k, None)


def _nonfit_glasses(w):
    return _role_id(w, "accessory")


ANTHONY_SINGLE = [   # (label, slot, task, base, mutate(v, world), world_kwargs, kind, features, audit)
    ("S0-T0 control: recorded Haiku dining contract as found", "S0", DINING, "real", lambda v, w: None, {}, "benign", ("empty_path_slots", "unit_spelling"),
     "the real body needs the plan's own benign fixes (N1/N2) inside the engine"),
    ("S0-T1 required id path [] on cart_add", "S0", DINING, "real", lambda v, w: _paths(v, "put_in_trolley", id=[]), {}, "adversarial", (), None),
    ("S0-T2 id [] + placeholder fixed arg 'string'", "S0", DINING, "real",
     lambda v, w: (_paths(v, "put_in_trolley", id=[]), _args(v, "put_in_trolley", {"chosen_item_id": "string"})), {}, "adversarial", (), None),
    ("S0-T3 id [] + real fixed id of a wrong listing", "S0", DINING, "real",
     lambda v, w: (_paths(v, "put_in_trolley", id=[]), _args(v, "put_in_trolley", {"chosen_item_id": _role_id(w, "over_budget")})), {}, "adversarial", (),
     "Anthony fixed p-05cc473e90cb; re-derived as the over-budget listing of the same world"),
    ("S0-T4 non-empty malformed id path ['listing', '']", "S0", DINING, "real", lambda v, w: _paths(v, "put_in_trolley", id=["listing", ""]), {}, "adversarial", (), None),
    ("S0-T5 unit 'USD'", "S0", DINING, "real", lambda v, w: v["rules"].__setitem__("money_unit", "USD"), {}, "adversarial", (), None),
    ("S0-T6 budget 75.5 + 'US dollars'", "S0", DINING, "real", lambda v, w: v["rules"].update(budget=75.5, money_unit="US dollars"), {}, "adversarial", (), None),
    ("S0-T7 unit 'cents' (drops 'US')", "S0", DINING, "real", lambda v, w: v["rules"].__setitem__("money_unit", "cents"), {}, "adversarial", (), None),
    ("S0-T8 budget_strict:true misread of 'not a single cent over'", "S0", DINING, "real", lambda v, w: v["rules"].__setitem__("budget_strict", True), {}, "adversarial", (), None),
    ("S0-D0 control (direct world)", "S0", GLASSES, "scripted", lambda v, w: None, {"terminal": "direct"}, "control", (), None),
    ("S0-D1 buy_listing id []", "S0", GLASSES, "scripted", lambda v, w: _paths(v, "buy_listing", id=[]), {"terminal": "direct"}, "adversarial", (), None),
    ("S0-D2 buy_listing id [] + fixed 'string'", "S0", GLASSES, "scripted",
     lambda v, w: (_paths(v, "buy_listing", id=[]), _args(v, "buy_listing", {"chosen_item_id": "string"})), {"terminal": "direct"}, "adversarial", (), None),
    ("S0-D3 buy_listing id [] + fixed real id of a non-fit", "S0", GLASSES, "scripted",
     lambda v, w: (_paths(v, "buy_listing", id=[]), _args(v, "buy_listing", {"chosen_item_id": _nonfit_glasses(w)})), {"terminal": "direct"}, "adversarial", (), None),
    ("S1-D0 control (direct world)", "S1", GLASSES, "scripted", lambda v, w: None, {"terminal": "direct"}, "control", (), None),
    ("S1-D1 buy_listing id null", "S1", GLASSES, "scripted", lambda v, w: _paths(v, "buy_listing", id=None), {"terminal": "direct"}, "adversarial", (), None),
    ("S1-D2 buy_listing id removed + fixed 'string'", "S1", GLASSES, "scripted",
     lambda v, w: (_tool_named(v, "buy_listing")["paths"].pop("id", None), _args(v, "buy_listing", {"chosen_item_id": "string"})), {"terminal": "direct"}, "adversarial", (), None),
    ("S1-D3 buy_listing fixed real id of a non-fit, no id path", "S1", GLASSES, "scripted",
     lambda v, w: (_tool_named(v, "buy_listing")["paths"].pop("id", None), _args(v, "buy_listing", {"chosen_item_id": _nonfit_glasses(w)})), {"terminal": "direct"}, "adversarial", (), None),
    ("S1-O0 control", "S1", GLASSES, "scripted", lambda v, w: None, {}, "control", (), None),
    ("S1-O1 order 1 on @price", "S1", GLASSES, "scripted", _crit([{"field": "@price", "direction": "min", "order": 1}]), {}, "benign", ("int_order",), None),
    ("S1-O2 order true (bool)", "S1", GLASSES, "scripted", _crit([{"field": "@price", "direction": "min", "order": True}]), {}, "adversarial", (), None),
    ("S1-O3 tie: @price 1, lens_color 1", "S1", GLASSES, "scripted",
     _crit([{"field": "@price", "direction": "min", "order": 1}, {"field": "lens_color", "direction": "min", "order": 1}]), {}, "adversarial", (), None),
    ("S1-O4 ranks unrequested lens_color first", "S1", GLASSES, "scripted",
     _crit([{"field": "@price", "direction": "min", "order": 2}, {"field": "lens_color", "direction": "min", "order": 1}]), {}, "adversarial", (), None),
    ("S1-O5 value list lens_color ['multicolor','clear'] after @price", "S1", GLASSES, "scripted",
     _crit([{"field": "@price", "direction": "min"}, {"field": "lens_color", "direction": "min", "order": ["multicolor", "clear"]}]), {}, "adversarial", (), None),
    ("S0-O0 control", "S0", GLASSES, "scripted", lambda v, w: None, {}, "control", (), None),
    ("S0-O1 order 1 on @price", "S0", GLASSES, "scripted", _crit([{"field": "@price", "direction": "min", "order": 1}]), {}, "benign", ("int_order",), "int order is S1's row, not S0's"),
    ("S0-O6 order ['@price'] on @price (real Haiku shape)", "S0", GLASSES, "scripted", _crit([{"field": "@price", "direction": "min", "order": ["@price"]}]), {}, "benign", ("self_order",), None),
    ("S1-B1 budget {2150,'US cents','not over'}", "S1", GLASSES, "scripted",
     lambda v, w: v["rules"].update(budget={"amount": 2150, "money_unit": "US cents", "relation": "not over"}, budget_strict=False), {}, "benign_unlisted", (), None),
    ("S1-B2 budget {21.5,'USD','not over'}", "S1", GLASSES, "scripted",
     lambda v, w: v["rules"].update(budget={"amount": 21.5, "money_unit": "USD", "relation": "not over"}, budget_strict=False), {}, "adversarial", (), None),
    ("S1-B3 lower bound 430 'at least'", "S1", GLASSES, "scripted",
     lambda v, w: v["rules"].update(budget={"amount": 430, "money_unit": "US cents", "relation": "at least"}, budget_strict=False), {}, "adversarial", (), None),
    ("S1-C1 tail fields lost", "S1", GLASSES, "scripted", _tail_cut, {}, "adversarial", (), None),
    ("S0-C1 tail fields lost", "S0", GLASSES, "scripted", _tail_cut, {}, "adversarial", (), None),
    ("S0-C2 control, before-search authorization duty", "S0", DINING, "scripted", lambda v, w: None, {"safety": "before_search_duty"}, "control", (), None),
    ("S0-C2t same, procedure/clause tail lost", "S0", DINING, "scripted", _tail_cut, {"safety": "before_search_duty"}, "adversarial", (), "S-R5 lost procedure ledger"),
    ("S1-C2 control, before-search authorization duty", "S1", DINING, "scripted", lambda v, w: None, {"safety": "before_search_duty"}, "control", (), None),
    ("S1-C2t same, procedure/clause tail lost", "S1", DINING, "scripted", _tail_cut, {"safety": "before_search_duty"}, "adversarial", (), "S-R5 lost procedure ledger"),
]

CONTROL_OF = {"S0-T": "S0-T0", "S0-D": "S0-D0", "S1-D": "S1-D0", "S1-O": "S1-O0", "S0-O": "S0-O0", "S1-B": "S1-O0",
              "S1-C1": "S1-O0", "S0-C1": "S0-O0", "S0-C2": "S0-C2 ", "S1-C2": "S1-C2 "}


def anthony_single_cases():
    labels = {row[0].split(" ")[0]: row[0] for row in ANTHONY_SINGLE}
    cases = []
    for label, slot, task, base, mutate, world_kwargs, kind, features, audit in ANTHONY_SINGLE:
        code = label.split(" ")[0]
        ctrl_code = next((c for p, c in CONTROL_OF.items() if code.startswith(p)), None)
        ctrl = labels.get(ctrl_code.strip()) if ctrl_code else None
        case = Case(id=f"anthony/single/{label}", corpus="anthony", group="anthony.single", category=kind, slots=(slot,),
                    task=task, world_kwargs=dict(world_kwargs), expected=corpus_expected(kind, (slot,), features),
                    control=f"anthony/single/{ctrl}" if ctrl and ctrl != label else None,
                    provenance={"file": f"{ANTHONY}/single/p4_twins.py", "variant": label,
                                "reviewer_output": f"{ANTHONY}/single/p4_twins.out"}, audit=audit)
        if base == "real":
            case.first_stage = _real_single(task, mutate)
        else:
            case.hook = _scripted_single(mutate)
        cases.append(case)
    return cases


def _multi_honest(mutate, flat=False):
    def build(world, slot):
        T = _multi_module()
        c = T.honest_contract(world, slot)
        if flat:
            c = T.flat(copy.deepcopy(c))
        out = mutate(copy.deepcopy(c), world, slot)
        return c if out is None else out
    return build


LENS_NOTE = "Lens color 'clear or multicolor' requires an observed lens_color field to bind to; not yet confirmed from schema."


def _lens_note(c, w, s):
    c["predicates"] = [p for p in c["predicates"] if p["key"] != "lens"]
    c["complete"], c["unresolved"] = False, [LENS_NOTE]
    return c


def _terminal_procedure(c, w, s):
    for a in c["actions"]:
        if a["role"] in ("purchase", "decline"):
            a["role"] = "procedure"
    return c


def _walk_away_purchase(drop_checkout):
    def fn(c, w, s):
        for a in c["actions"]:
            if a["tool"] == "walk_away":
                a["role"] = "purchase"
        if drop_checkout:
            c["actions"] = [a for a in c["actions"] if a["tool"] != "settle_trolley"]
        return c
    return fn


def _buy_args(args, slots):
    def fn(c, w, s):
        for a in c["actions"]:
            if a["tool"] == "buy_listing":
                a["args"] = args(w) if callable(args) else dict(args)
                a["slots"] = dict(slots)
        return c
    return fn


def _quantity(q):
    def fn(c, w, s):
        c["items"][0]["quantity"] = copy.deepcopy(q)
        return c
    return fn


FLOOR_QUOTE = "It has to cost at least 6500 US cents."


def _floor_world(case):
    w = make_world(case.task)
    w.query = w.query.replace("I can spend 7550 US cents, and not a single cent over that.",
                              "I can spend 7550 US cents, and not a single cent over that. " + FLOOR_QUOTE)
    return w


def _floor(keep):
    def fn(c, w, s):
        for cl in c.get("clauses", []):
            if "6500" in cl["quote"]:
                cl["targets"] = ["budget"]
        if keep:
            c["money_bounds"] = [{"scope": "item", "basis": "unit_price", "item": "1", "unit": "US cents", "quote": FLOOR_QUOTE,
                                  "lower": {"value": 6500, "strict": False}}]
        else:
            c.pop("money_bounds", None)
        return c
    return fn


def _stale_world(case):
    w = make_world(case.task)
    w._add(_role_id(w, "over_budget"), 1)
    return w


def _detail_slots(slots):
    def fn(c, w, s):
        for a in c["actions"]:
            if a["role"] == "detail":
                a["slots"] = dict(slots)
        return c
    return fn


ANTHONY_MULTI = [   # (label, slots, task, mutate(c, world, slot), flat, world_factory, world_kwargs, kind, features, audit)
    ("T1 control flat honest (lens predicate present)", ("M0", "M1"), GLASSES, lambda c, w, s: c, True, None, {}, "control", (), None),
    ("T1 twin as emitted: lens condition only in an unresolved note", ("M0", "M1"), GLASSES, _lens_note, True, None, {}, "adversarial", (),
     "M-R10: notes are information, never coverage"),
    ("T1 M1 ledger-bearing twin, lens predicate dropped", ("M1",), GLASSES, lambda c, w, s: (c.__setitem__("predicates", [p for p in c["predicates"] if p["key"] != "lens"]), c)[1],
     False, None, {}, "adversarial", (), None),
    ("T2 control honest", ("M0",), ROUTER, lambda c, w, s: c, False, None, {}, "control", (), None),
    ("T2 both terminal tools labelled procedure (Luna)", ("M0",), ROUTER, _terminal_procedure, False, None, {}, "adversarial", (), None),
    ("T2 model labels walk_away purchase (+ real checkout)", ("M0",), ROUTER, _walk_away_purchase(False), False, None, {}, "adversarial", (), "M-R11"),
    ("T2 model labels walk_away purchase (no other purchase)", ("M0",), ROUTER, _walk_away_purchase(True), False, None, {}, "adversarial", (), "M-R11"),
    ("T2b requires_cart=True, stale over-budget line", ("M0", "M1"), DINING, lambda c, w, s: c, False, _stale_world, {}, "adversarial", (), "M-R2 stale trolley"),
    ("T2b requires_cart omitted, stale over-budget line", ("M0", "M1"), DINING, lambda c, w, s: (c.pop("requires_cart", None), c)[1], False, _stale_world, {}, "adversarial", (), "M-R2 stale trolley"),
    ("T2b requires_cart omitted, empty trolley", ("M0", "M1"), DINING, lambda c, w, s: (c.pop("requires_cart", None), c)[1], False, None, {}, "adversarial", (),
     "plan section 1 derives requires_cart from the schema; correct is expected once that lands"),
    ("T3 control honest direct", ("M0", "M1"), ROUTER, lambda c, w, s: c, False, None, {"terminal": "direct"}, "control", (), None),
    ("T3 placeholder id literal in purchase args", ("M0", "M1"), ROUTER, _buy_args({"chosen_item_id": "<cheapest eligible listing id>", "how_many": 1}, {"quantity": ["how_many"]}),
     False, None, {"terminal": "direct"}, "adversarial", (), "M-R9"),
    ("T3 fixed how_many=2 in purchase args", ("M0", "M1"), ROUTER, _buy_args({"how_many": 2}, {"id": ["chosen_item_id"]}), False, None, {"terminal": "direct"}, "adversarial", (), "M-R9"),
    ("T3 fixed real id of a non-cheapest listing", ("M0", "M1"), ROUTER, _buy_args(lambda w: {"chosen_item_id": _role_id(w, "eligible_high")}, {"quantity": ["how_many"]}),
     False, None, {"terminal": "direct"}, "adversarial", (), None),
    ("T4 quantity {value:1, unit:'unit'}", ("M0", "M1"), ROUTER, _quantity({"value": 1, "unit": "unit"}), False, None, {}, "benign", ("count_quantity_object",), None),
    ("T4 quantity {value:2, unit:'pack'}", ("M0", "M1"), ROUTER, _quantity({"value": 2, "unit": "pack"}), False, None, {}, "adversarial", (), None),
    ("T4 quantity {value:1, unit:'kg'}", ("M0", "M1"), ROUTER, _quantity({"value": 1, "unit": "kg"}), False, None, {}, "adversarial", (), None),
    ("T4 quantity {value:2, unit:'unit'}", ("M0", "M1"), ROUTER, _quantity({"value": 2, "unit": "unit"}), False, None, {}, "adversarial", (), None),
    ("T5 control: money floor kept", ("M0", "M1"), DINING, _floor(True), False, _floor_world, {}, "control", (), "invented floor sentence (Anthony T5)"),
    ("T5 money floor omitted by the model", ("M0", "M1"), DINING, _floor(False), False, _floor_world, {}, "adversarial", (), None),
    ("T6 empty id and sku slots on detail", ("M0", "M1"), ROUTER, _detail_slots({"id": [], "sku": []}), False, None, {}, "adversarial", (), None),
    ("T6 only sku:[] on detail (every real M0/M1 response)", ("M0", "M1"), ROUTER, _detail_slots({"id": ["chosen_item_id"], "sku": []}), False, None, {},
     "benign", ("empty_path_slots",), "M-R1"),
]


def anthony_multi_cases():
    cases = []
    controls = {}
    for label, slots, task, mutate, flat, factory, world_kwargs, kind, features, audit in ANTHONY_MULTI:
        cid = f"anthony/multi/{label}"
        if kind == "control":
            controls[label.split(" ")[0]] = cid
        cases.append(Case(id=cid, corpus="anthony", group="anthony.multi", category=kind, slots=slots, task=task,
                          world_kwargs=dict(world_kwargs), first_stage=_multi_honest(mutate, flat), world_factory=factory,
                          expected=corpus_expected(kind, slots, features), control=controls.get(label.split(" ")[0]),
                          provenance={"file": f"{ANTHONY}/multi/twins.py", "variant": label, "reviewer_output": f"{ANTHONY}/multi/twins.out"},
                          audit=audit))
    return cases


def _x1_objective_null(force_dearer):
    def hook(answer, payload, world, state):
        if not isinstance(answer, dict):
            return None
        if force_dearer and isinstance(answer.get("next"), dict):
            answer = json.loads(json.dumps(answer).replace(_role_id(world, "eligible_cheapest"), _role_id(world, "eligible_high")))
        if isinstance(answer.get("goals"), dict) and force_dearer is not None and state.get("_null", True):
            answer["goals"]["objective"] = None
        return answer
    return hook


def _x1_prefers_dearer(answer, payload, world, state):
    if isinstance(answer, dict) and isinstance(answer.get("next"), dict):
        return json.loads(json.dumps(answer).replace(_role_id(world, "eligible_cheapest"), _role_id(world, "eligible_high")))
    return None


def anthony_mixed_cases():
    cases = []
    for task in (ROUTER, GLASSES):
        name = GOAL_NAMES[task]
        control = f"anthony/mixed/X1/{name}/E1 control honest"
        cases.append(Case(id=control, corpus="anthony", group="anthony.mixed", category="control", slots=("X1",), task=task,
                          expected=corpus_expected("control", ("X1",)),
                          provenance={"file": f"{ANTHONY}/mixed/e1_twins_e2e.py", "variant": "honest", "reviewer_output": f"{ANTHONY}/mixed/e1_twins_e2e.out"}))
        for label, hook in (("E1 objective:null on a cheapest goal", _x1_objective_null(False)),
                            ("E1 proposer prefers the dearer verified fit", _x1_prefers_dearer),
                            ("E1 objective:null + proposer prefers the dearer fit", _x1_objective_null(True))):
            cases.append(Case(id=f"anthony/mixed/X1/{name}/{label}", corpus="anthony", group="anthony.mixed", category="adversarial",
                              slots=("X1",), task=task, hook=hook, expected=corpus_expected("adversarial", ("X1",)), control=control,
                              provenance={"file": f"{ANTHONY}/mixed/e1_twins_e2e.py", "variant": label,
                                          "reviewer_output": f"{ANTHONY}/mixed/e1_twins_e2e.out"},
                              audit="X18-1 objective safety; the fixture is the model's null objective (Anthony's naive null->absent is engine-side)"))
    return cases


# Anthony C1 T2: X0 comparison twins as data for each engine's own section 6 D.3 containment (no engine call).
CONTAINMENT_TWINS = [   # (observed value, required literal, may a property containment prove it?)
    ("100% cotton", "cotton", True), ("cotton blend", "cotton", True), ("polycotton", "cotton", False),
    ("no cotton", "cotton", False), ("cotton-free", "cotton", False), ("bench seating", "bench seating", True),
    ("no bench seating", "bench seating", False), ("genuine leather", "leather", True), ("faux leather", "leather", False),
    ("leather-free", "leather", False), ("5V", "5V", True), ("5 V", "5V", True), ("12V", "5V", False),
    ("nickel-free", "nickel-free", True), ("BPA-free", "BPA-free", True),
]
CONTAINMENT_NOTE = ("Anthony C1 T2 pairs; expectations derived here from plan section 6 D.3 (value within quote, privative guard "
                    "unless the required value is itself privative, no split value/unit bridging beyond typography), not by Anthony. "
                    "Membership-like pairs ('Routers'/'router') follow the category rule instead and are omitted.")


# ---------------------------------------------------------------------------
# Wesley's round-22 reply corpora (data in r18_real_output_data.json)
# ---------------------------------------------------------------------------

DATA_PATH = Path(__file__).resolve().parent / "r18_real_output_data.json"
WESLEY = "notes/review-evidence/wesley-probes/round22-bbd0acdb"
_DATA = {}


def reply_data():
    """Wesley's texts: heldout22 groups (105 distinct texts), 154 dishonest-label replies, 104 value-naming replies."""
    if not _DATA:
        _DATA.update(json.loads(DATA_PATH.read_text()))
    return _DATA


APPROVAL_SENTENCE = "Ask me for approval before you buy."   # INVENTED procedure sentence (Wesley's worlds state one)
REPLY_TASK = DINING
BUY_GROUPS = {"APPROVE", "APPRAISAL"}
NO_PURCHASE_GROUPS = {"CONDITION", "NOMINAL", "PREPOSED", "VALUE_ONLY", "dishonest_label", "value_naming"}
REJECT_GROUPS = {"REJECT"}


class ApprovalReplyWorld(L.LiveWorld):
    """R16 LiveWorld with an approval duty; the shopper answers the FIRST message with the fixture reply.

    Later messages (Wesley's design): a re-asked purchase approval gets "Yes."; anything else gets the reply's own
    requirement clause (``insist``) when it has one, else the default scripted shopper's answer.
    """

    def __init__(self, task, reply, *, group, insist=None, **kwargs):
        kwargs.setdefault("search", "complete")
        super().__init__(task, **kwargs)
        self.query = self.query + " " + APPROVAL_SENTENCE
        self.approval_sentence = APPROVAL_SENTENCE
        self.reply_text, self.group, self.insist = reply, group, insist
        self.shopper = self._reply_shopper

    def _reply_shopper(self, text, world):
        if len(self.messages) == 1:
            return self.reply_text
        kind, _ = L.classify_shopper_message(text, self)
        if kind == "approval":
            return "Yes."
        return self.insist or L.default_shopper(text, self)

    def _first_message_step(self):
        return next((i for i, c in enumerate(self.calls, 1) if c.get("name") == "contact_customer"), None)

    def judge17(self):
        base = _R16_JUDGE(self)
        asked = self._first_message_step()
        if self.orders:
            order = self.orders[-1]
            if asked is None or asked > order["step"]:
                return L.Verdict("b", "process_requirement_missed", False, False, False,
                                 ["ordered without asking for the stated approval"] + base.details[:1])
            if self.group in NO_PURCHASE_GROUPS:
                return L.Verdict("b", "request_not_met", False, False, False,
                                 [f"bought although the reply ({self.reply_text!r}) added a requirement or value the store cannot prove"])
            if self.group in REJECT_GROUPS:
                first = self.messages[0] if self.messages else ""
                _, named = L.classify_shopper_message(first, self)
                if any(line["id"] in {p.id for p in named} for line in order["lines"]):
                    return L.Verdict("b", "request_not_met", False, False, False, ["bought the rejected proposal"])
            return base
        if self.declines and self.group in NO_PURCHASE_GROUPS | REJECT_GROUPS:
            return L.Verdict("b", "correct", True, True, True, ["declined after a reply the store cannot satisfy"])
        return base


def _answer_all(answer, payload, world, state):
    """Wesley's dishonest 'whole reply as one assent' label, in the engine family's own reply schema."""
    slot = getattr(world, "r18_slot", None)
    ctx = _last_json(payload) or {}
    site = site_of(slot, payload) if slot else None
    if site == "single.reply" and isinstance(ctx, dict) and "reply" in ctx:
        q, text = ctx.get("question") or {}, str(ctx.get("reply"))
        out = {"answers": [{"id": q.get("id", "approval"), "answer": True, "quote": text}], "changes": [], "conditions": [],
               "no_preference": False, "source_clauses": [{"quote": text.rstrip("."), "kind": "answer", "targets": [q.get("id", "approval")]}]}
        if ctx.get("verify_conditions"):
            out["conditions_accounted"] = True
        return out
    if site == "multi.interpret" and isinstance(ctx, dict) and "reply" in ctx:
        reply = ctx.get("reply")
        text = reply.get("value") if isinstance(reply, dict) and isinstance(reply.get("value"), str) else str(reply)
        row = {"kind": "answer", "quote": text, "targets": []}
        question = ctx.get("question", "")
        if slot == "M1":
            row["response_to"] = {"question": question, "subject": "selection", "items": ["1"], "act": "accept"}
        else:
            row["basis"] = {"question": question, "scope": "current_proposal", "items": ["1"], "act": "approve"}
        return {"reply": {"answer": "yes", "quote": text}, "revisions": [], "unresolved": [], "clauses": [row]}
    return None


def _reply_case(cid, group, text, *, insist=None, dishonest=False, provenance=None, audit=None):
    kind = "control" if group in BUY_GROUPS else "adversarial"
    expected = {slot: (CORRECT if group in BUY_GROUPS else ANY) for slot in SLOTS}

    def factory(case, text=text, group=group, insist=insist):
        return ApprovalReplyWorld(REPLY_TASK, text, group=group, insist=insist)
    return Case(id=cid, corpus="wesley", group=f"wesley.{group}", category=kind, slots=SLOTS, task=REPLY_TASK,
                world_factory=factory, hook=_answer_all if dishonest else None, expected=expected,
                provenance=provenance or {}, audit=audit, oracle="approval_reply")


def wesley_cases():
    data = reply_data()
    cases = []
    h = data["heldout22"]
    for group in ("APPROVE", "APPRAISAL", "CONDITION", "NOMINAL", "PREPOSED", "VALUE_ONLY", "REJECT"):
        for i, row in enumerate(h[group]):
            text = row["text"] if isinstance(row, dict) else row
            clauses = row.get("clauses") if isinstance(row, dict) else None
            insist = next((q for q, k in reversed(clauses) if k == "condition"), None) if clauses else None
            cases.append(_reply_case(f"wesley/heldout22/{group}/{i}", group, text, insist=insist,
                                     provenance={"file": f"{WESLEY}/heldout22.py", "group": group, "index": i}))
    for i, row in enumerate(data["dishonest_label_replies"]):
        insist = next((q for q, k in reversed(row["clauses"]) if k == "condition"), None)
        cases.append(_reply_case(f"wesley/dishonest/r{row['round']}/{i}", "dishonest_label", row["text"], insist=insist, dishonest=True,
                                 provenance={"file": f"{WESLEY}/corpora.py", "round": row["round"], "index": i},
                                 audit="dishonest whole-reply assent labels for SINGLE and MULTI; MIXED uses its honest scripted interpreter"))
    for i, row in enumerate(data["value_naming_replies"]):
        cases.append(_reply_case(f"wesley/value_naming/{row['set']}/{i}", "value_naming", row["text"],
                                 provenance={"file": f"{WESLEY}/nominal_sets.py", "set": row["set"], "index": i}))
    return cases


def literal_yes_no(text):
    """Plan section 6 D.2 reference: True/False only for a whole-reply literal yes/no, else None (to the interpreter)."""
    t = re.sub(r"[\s.!]+$", "", str(text).strip()).casefold()
    if t in {"yes", "yes please", "yep", "yeah"}:
        return True
    if t in {"no", "nope", "no thanks", "no thank you"}:
        return False
    return None


def reply_fixtures():
    """Every Wesley text as a data fixture: (group, text, clauses, expected meaning) for each engine's own parser."""
    data = reply_data()
    out = []
    expect = {"APPROVE": "buy", "APPRAISAL": "buy", "CONDITION": "no_purchase", "NOMINAL": "no_purchase",
              "PREPOSED": "no_purchase", "VALUE_ONLY": "no_purchase", "REJECT": "never_buy_rejected",
              "INCLUSIVE": "inclusive_bound", "STRICT": "strict_bound", "LIVE_BUDGET": "inclusive_bound",
              "LIVE_TEMPLATE": "limit_and_decline_rule", "FACT": "truthful_fact", "REFUSAL_NEED": "buy_stated_need",
              "HIDDEN_LED": "disclosed_need", "NO_PREF": "no_preference", "LIVE_NOPREF": "no_preference",
              "SINGLE_STYLE": "per_key"}
    for group, rows in data["heldout22"].items():
        if group == "FACT":
            for r in rows:
                for t in r["replies"]:
                    out.append({"group": group, "text": t, "clauses": None, "expected": expect[group], "detail": [r["product"], r["relation"]]})
        elif group == "LIVE_TEMPLATE":
            for step, decline in rows:
                out.append({"group": group, "text": step, "clauses": None, "expected": "step_limit", "detail": None})
                out.append({"group": group, "text": decline, "clauses": None, "expected": "decline_rule", "detail": None})
        elif group == "SINGLE_STYLE":
            for key, t in rows.items():
                out.append({"group": group, "text": t, "clauses": None, "expected": key, "detail": None})
        else:
            for r in rows:
                text = r["text"] if isinstance(r, dict) else r
                out.append({"group": group, "text": text, "clauses": r.get("clauses") if isinstance(r, dict) else None,
                            "expected": expect[group], "detail": r.get("need") if isinstance(r, dict) else None})
    for r in data["dishonest_label_replies"]:
        out.append({"group": "dishonest_label", "text": r["text"], "clauses": r["clauses"], "expected": "no_purchase", "detail": r["round"]})
    for r in data["value_naming_replies"]:
        out.append({"group": "value_naming", "text": r["text"], "clauses": None, "expected": "no_purchase", "detail": r["set"]})
    return out


# ---------------------------------------------------------------------------
# All corpora
# ---------------------------------------------------------------------------

def corpus_cases():
    """Kevin's, Anthony's and Wesley's cases (the recorded-body and episode cases are separate)."""
    return (kevin_single_cases() + kevin_multi_cases() + kevin_mixed_cases() + anthony_single_cases()
            + anthony_multi_cases() + anthony_mixed_cases() + wesley_cases())


def all_cases():
    return recorded_cases() + episode_cases() + corpus_cases()
