"""End-to-end runner: real (or mutated real) compile output, honest relate/interpret, R16 LiveWorld.

e2e(slot, path, task, compiles, **world_kw) -> summary dict
`compiles` is a list; compile call k gets compiles[min(k, len-1)] (dict -> JSON, str -> raw content,
("trunc", str) -> finish_reason=length).
"""
from __future__ import annotations

import collections
import copy
import json
import re
import sys
import traceback

sys.path.insert(0, "/tmp/oro-private-test-deps")
sys.path.insert(0, "/work/_tensor/oro/private/oro/tests")
sys.path.insert(0, "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r18-bbd0acdb/review-multi/tools")
import r16_live_worlds as L  # noqa: E402
import harness as H  # noqa: E402
from test_six_candidate_r16_multi_live_acceptance import honest_interpret  # noqa: E402


def _norm(s):
    return re.sub(r"[^a-z0-9+./-]", "", str(s).casefold())


def smart_relate(world, ctx):
    """An honest relate model: exact aisle membership; literal value relations incl. split value+unit."""
    spec = world.spec
    o = ctx.get("observation", {})
    if not isinstance(o, dict) or "id" not in o:
        return {"meanings": [], "values": [], "bindings": []}
    source = str(ctx.get("source", ""))
    meanings = [{"item": str(k), "id": o["id"], "sku": "", "member": o.get("aisle_name") == spec.aisle, "source": source,
                 "quote": str(o.get("aisle_name", ""))} for k in ctx.get("items", {})]
    facts = o.get("facts", {}) if isinstance(o.get("facts"), dict) else {}
    values = []
    for key, row in (ctx.get("predicates") or {}).items():
        if not isinstance(row, dict):
            continue
        f = str(row.get("field", ""))
        actual = facts.get(f, facts.get(f.replace("_", " "), facts.get(f.replace(" ", "_"))))
        if not isinstance(actual, str) or row.get("op") not in ("eq", "ne", "one_of"):
            continue
        val, unit = row.get("value"), row.get("unit") or ""
        if isinstance(val, list):
            same = any(_norm(actual) == _norm(v) for v in val)
            expected = val
        else:
            same = _norm(actual) in {_norm(val), _norm(f"{val}{unit}")}
            expected = val
        values.append({"item": str(row.get("item", "1")), "id": o["id"], "sku": "", "field": f, "actual": actual,
                       "expected": expected, "relation": "equal" if same else "different", "source": source, "quote": actual})
    return {"meanings": meanings, "values": values, "bindings": []}


def e2e(slot, path, task, compiles, relate=smart_relate, watchdog=120, world=None, **world_kw):
    module = L.load_engine(slot, path=path)
    log = []
    H._wrap_validator(module, slot, log)
    world = world or L.LiveWorld(task, **({"search": "complete"} | world_kw))
    k = [0]
    purposes = []

    def responder(payload, proxy):
        system = payload["messages"][0]["content"]
        purpose = "compile" if system.startswith("Extract a shopping constraint-table") else \
            "relate" if system.startswith("Interpret an actually opened listing") else "interpret"
        purposes.append((purpose, payload.get("model", "").split("/")[-1], payload.get("max_tokens")))
        if purpose == "compile":
            c = compiles[min(k[0], len(compiles) - 1)]
            k[0] += 1
            if isinstance(c, tuple) and c[0] == "trunc":
                return L.Truncated(c[1])
            return copy.deepcopy(c)
        ctx = json.loads(payload["messages"][-1]["content"])
        if purpose == "relate":
            return relate(world, ctx)
        return honest_interpret(world, ctx, slot)

    res = L.run_engine(module, world, responder, watchdog=watchdog)
    v = res.verdict.as_dict() if res.verdict else {}
    order = world.orders[-1]["lines"] if world.orders else None
    bought = None
    if order:
        p = world.product(order[0]["id"])
        bought = (p.role if p else order[0]["id"], p.price if p else None, order[0].get("how_many"))
    blocked = [e for e in res.events if isinstance(e, dict) and e.get("event") in ("blocked", "episode")]
    return {"validator": ["ACCEPTED" if x["ok"] else f"{x['func']}:{x['line']} {x['msg'][:120]}" for x in log],
            "purposes": purposes, "n_world": len(world.calls), "world_calls": [c.get("name") for c in world.calls],
            "messages": [m if isinstance(m, str) else m for m in world.messages][:4], "bought": bought,
            "declines": [d.get("note", "")[:100] for d in world.declines], "verdict": v.get("category"),
            "details": v.get("details"), "error": res.error, "hung": res.hung,
            "stop": [{k2: e.get(k2) for k2 in ("event", "stage", "reason", "reason_code", "outcome") if e.get(k2) is not None} for e in blocked][-2:]}


def short(r):
    return (f"val={r['validator']} | world={r['n_world']} calls {collections.Counter(r['world_calls']).most_common(6)} | "
            f"msgs={len(r['messages'])} | bought={r['bought']} | declines={r['declines']} | verdict={r['verdict']} "
            f"{r['details']} | stop={r['stop']} | err={r['error']}")
