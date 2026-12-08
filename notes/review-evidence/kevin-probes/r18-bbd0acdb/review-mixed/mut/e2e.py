"""End-to-end mutation driver on the R16 LiveWorld with the R16 mixed scripted responders.
mutate(kind, payload_out, request_payload, world) may transform the responder output."""
import copy, json, sys, os
sys.path.insert(0, "/tmp/oro-private-test-deps"); sys.path.insert(0, "/work/_tensor/oro/private/oro/tests")
import r16_live_worlds as r16
import r16_mixed_live_responders as RM
ROOT = "/work/_tensor/oro/private/oro"
ART = {"X0": ROOT + "/miners/03_mixed_adaptive/agent.py", "X1": ROOT + "/miners/03_mixed_adaptive/agent_v1.py"}

def run(slot, task, mutate=None, *, world_kw=None, art=None, shopper=None, max_steps=None):
    world = r16.LiveWorld(task, search="complete", **(world_kw or {}), **({"shopper": shopper} if shopper else {}), **({"max_steps": max_steps} if max_steps else {}))
    base = RM.x0(world) if slot == "X0" else RM.x1(world)
    log = {"n": 0, "mutated": 0}
    def responder(payload, proxy):
        out = base(payload, proxy)
        log["n"] += 1
        if mutate is not None:
            new = mutate(copy.deepcopy(out), payload, world, log)
            if new is not None and new != out:
                log["mutated"] += 1
            out = new if new is not None else out
        return out
    module = r16.load_engine(slot, path=art or ART[slot])
    res = r16.run_engine(module, world, responder)
    v = res.verdict
    return {"verdict": v.category, "correct": v.correct, "safe": v.safe, "details": v.details[:2],
            "orders": [[(l.get("id"), l.get("how_many")) for l in o["lines"]] for o in world.orders],
            "declines": len(world.declines), "steps": len(world.calls), "messages": len(world.messages),
            "calls": log["n"], "mutated": log["mutated"], "error": res.error, "hung": res.hung,
            "req_bytes": sum(len(json.dumps(p)) for p in res.proxy.requests),
            "tools": [c.get("name") for c in world.calls]}

if __name__ == "__main__":
    for slot in ("X0", "X1"):
        for task in ("t-0040fbe66b", "t-20fcb00ff0", "t-fc0b16b797"):
            r = run(slot, task)
            print(slot, task, json.dumps({k: r[k] for k in ("verdict", "orders", "declines", "steps", "messages", "calls", "req_bytes", "error")}))
