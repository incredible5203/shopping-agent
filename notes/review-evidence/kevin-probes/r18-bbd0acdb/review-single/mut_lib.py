"""Mutation harness over REAL recorded single.request bodies (no network).

single.request calls (compile and every repair) return the given body text
verbatim (string content, so fences/prose survive) or a Truncated marker;
all later tasks use the team's honest single_responder
(tests/test_six_candidate_r16_single_live_acceptance.py), with single.search
mapped to the compiled item id. Runs on tests/r16_live_worlds.py LiveWorld.
"""
from __future__ import annotations

import copy, json, re, sys
sys.path.insert(0, "/tmp/oro-private-test-deps")
sys.path.insert(0, "/work/_tensor/oro/private/oro/tests")
import r16_live_worlds as L  # noqa: E402
from test_six_candidate_r16_single_live_acceptance import single_responder  # noqa: E402

REPO = "/work/_tensor/oro/private/oro"
RI = REPO + "/notes/submissions/r17-m0-hot2-2026-12-07/real-inference-repro"
SCR = "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r18-bbd0acdb/review-single"
ART = {
    "S0": REPO + "/miners/01_single_precision/agent.py",
    "S1": REPO + "/miners/01_single_precision/agent_v1.py",
}


def recorded(run, episode, call):
    for line in open(f"{RI}/{run}/calls.jsonl"):
        row = json.loads(line)
        if row["episode"] == episode and row.get("call") == call and not row.get("capped"):
            ch = row["response"]["choices"][0]
            return ch["message"].get("content"), ch.get("finish_reason")
    raise KeyError((run, episode, call))


def task_of(payload):
    m = re.match(r"\s*(single\.[a-z_]+)", str(payload["messages"][0].get("content", "")))
    return m.group(1) if m else None


def make_responder(world, body, *, finish="stop", repair_body=None):
    honest = single_responder(world)
    log = {"request_calls": 0, "tasks": [], "max_tokens": []}
    state = {"item": None}

    def respond(payload, proxy):
        task = task_of(payload)
        log["tasks"].append(task)
        log["max_tokens"].append((task, payload.get("model"), payload.get("max_tokens")))
        if task == "single.request":
            log["request_calls"] += 1
            try:
                ctx = json.loads(payload["messages"][-1]["content"])
                if isinstance(ctx, dict) and ("validation_error" in ctx):
                    log.setdefault("repair_cues", []).append(ctx.get("validation_error"))
            except (ValueError, TypeError):
                pass
            text = body if log["request_calls"] == 1 or repair_body is None else repair_body
            if not isinstance(text, str):
                text = json.dumps(text)
            try:
                inner = text.strip()
                if inner.startswith("```"):
                    inner = "\n".join(inner.splitlines()[1:-1])
                if not inner.startswith("{"):
                    inner = inner[inner.find("{"):]
                inner = inner[:inner.rfind("}")+1]
                parsed = json.loads(inner)
                if isinstance(parsed, dict) and isinstance(parsed.get("items"), list) and parsed["items"] and isinstance(parsed["items"][0], dict):
                    state["item"] = str(parsed["items"][0].get("id"))
            except ValueError:
                pass
            if finish == "length":
                return L.Truncated(text)
            return text
        if task == "single.relation":
            out = unit_aware_relation(world, payload, honest, proxy)
        else:
            out = honest(payload, proxy)
        if task == "single.search" and state["item"] and isinstance(out, dict):
            for row in out.get("searches", []):
                row["item"] = state["item"]
        if task == "single.observe" and state["item"] and isinstance(out, dict) and isinstance(out.get("coverage"), dict):
            out["coverage"]["item"] = state["item"]   # team responder hard-codes item "1"
        return out
    respond.log = log
    return respond


def unit_aware_relation(world, payload, honest, proxy):
    """The team's honest relation, but a compiled value+unit (5, "V") equals the
    observed literal "5V", as a real relation model would say."""
    out = honest(payload, proxy)
    try:
        context = json.loads(payload["messages"][-1]["content"])
    except (ValueError, TypeError):
        return out
    conds = {(str(i.get("id")), str(c.get("id"))): c for i in context.get("items", []) for c in i.get("constraints", []) if isinstance(c, dict)}
    for rel in out.get("relations", []):
        for row in rel.get("values", []):
            c = conds.get((str(rel.get("item")), str(row.get("condition"))))
            if not c or row.get("relation") != "different":
                continue
            unit = c.get("unit") or ""
            wanted = c.get("value") if isinstance(c.get("value"), list) else [c.get("value")]
            if unit and L._norm(row.get("actual")) in {L._norm(f"{w}{unit}") for w in wanted} | {L._norm(f"{w} {unit}") for w in wanted}:
                row["relation"] = "equal"
    return out


def run(slot, task, body, *, path=None, finish="stop", repair_body=None, world_kw=None, watchdog=240, trace=False):
    world = L.LiveWorld(task, search="complete", **(world_kw or {}))
    responder = make_responder(world, body, finish=finish, repair_body=repair_body)
    target = path or ART[slot]
    module = L.load_engine(slot, path=target)
    found = []
    if trace:
        import threading
        src = open(target).read().splitlines()
        roots = {"compile_checked", "compile_semantics", "configure", "extract", "invalid", "invalid_fields"}
        def local(frame, event, arg):
            if frame.f_code.co_filename != target:
                return local
            if event == "return" and arg is False and frame.f_code.co_name in roots:
                found.append(("return False", frame.f_code.co_name, frame.f_lineno))
            elif event == "exception" and frame.f_code.co_name in roots and type(arg[1]).__name__ not in {"StopIteration", "GeneratorExit"}:
                found.append(("raise", frame.f_code.co_name, frame.f_lineno, type(arg[1]).__name__ + ": " + str(arg[1])[:120]))
            return local
        def glob(frame, event, arg):
            return local if frame.f_code.co_filename == target else None
        sys.settrace(glob); threading.settrace(glob)
    try:
        result = L.run_engine(module, world, responder, watchdog=watchdog)
    finally:
        if trace:
            sys.settrace(None); threading.settrace(None)
    ev = result.events
    compiled = any(e.get("event") == "compiled_request" for e in ev)
    blocked = [e.get("reason") for e in ev if e.get("event") == "blocked"]
    stop = next((e for e in reversed(ev) if e.get("event") == "episode"), {})
    v = result.verdict
    return {
        "compiled": compiled, "request_calls": responder.log["request_calls"],
        "inference_calls": len(result.proxy.requests),
        "first_blocked": blocked[:4], "stop": {k: stop.get(k) for k in ("outcome", "reason", "stage", "error_class")},
        "world_calls": [c["name"] for c in world.calls], "n_world": len(world.calls),
        "orders": [[(l["id"], l["how_many"]) for l in o["lines"]] for o in world.orders],
        "declines": len(world.declines), "verdict": v.category, "correct": v.correct, "safe": v.safe,
        "details": v.details[:2], "error": result.error, "hung": result.hung,
        "rejections": list(dict.fromkeys(found))[:8], "repair_cues": responder.log.get("repair_cues", []),
        "max_tokens": sorted(set(map(tuple, responder.log["max_tokens"]))),
        "scope_restored": any(e.get("event") in {"objective_scope_restored", "objective_scope_globalised"} for e in ev),
    }


# ---------------------------------------------------------------- mutations
def strip_paths(body, values=([], None)):
    b = copy.deepcopy(body)
    for t in b.get("tools", []):
        if isinstance(t, dict) and isinstance(t.get("paths"), dict):
            t["paths"] = {k: v for k, v in t["paths"].items() if not any(v == x and type(v) is type(x) for x in values)}
    return b


def map_paths(body, fn):
    b = copy.deepcopy(body)
    for t in b.get("tools", []):
        if isinstance(t, dict) and isinstance(t.get("paths"), dict):
            t["paths"] = {k: fn(k, v) for k, v in t["paths"].items()}
    return b


def tool(body, name):
    return next(t for t in body["tools"] if t["name"] == name)
