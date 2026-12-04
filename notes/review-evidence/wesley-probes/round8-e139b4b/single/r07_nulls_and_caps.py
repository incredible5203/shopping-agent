"""C2 nulls in later extractions (persistent vs one-shot) and the pinned/specialist time cap.
Plain world, approval, ideal model; a hook nulls one field of one task either on every call (persistent)
or only on the first call of that task (repairable)."""
from base7 import *
AG = with_history()
Q = "Buy one red widget under 100 credits. Ask me for approval before you buy."

def nulling(task, field, persistent, nested=None):
    state = {"n": 0}
    def wrap(model):
        orig = model.answer
        def answer(payload):
            t = payload["messages"][0]["content"].split("\n", 1)[0]
            out = orig(payload)
            if t == task:
                state["n"] += 1
                if persistent or state["n"] == 1:
                    out = copy.deepcopy(out)
                    if nested:
                        for row in out.get(nested, []):
                            if isinstance(row, dict):
                                row[field] = None
                    else:
                        out[field] = None
            return out
        model.answer = answer
    return wrap

def go(label, task, field, nested=None):
    for persistent in (True, False):
        def b(which, persistent=persistent):
            w = World([product("w1", "Red widget", 45), product("w2", "Red widget deluxe", 60)], Q)
            return w, contract(w, approval="Ask me for approval before you buy"), {}
        for which, agent in AG.items():
            world, compiled, hooks = b(which)
            model = H.Model(world, compiled)
            nulling(task, field, persistent, nested)(model)
            agent.ProxyClient = lambda **kw: model
            events, err = [], None
            try:
                agent.run_episode(world.episode(), telemetry=events)
            except Exception as e:  # noqa
                err = repr(e)
            fin = next((e for e in reversed(events) if e.get("event") == "episode"), {})
            print(f"[{which}] {label} {'persistent' if persistent else 'one-shot':10s} -> {world.outcome:10s} steps={len(world.calls)} mc={len(model.requests)} ep={fin.get('outcome')}/{fin.get('error_class')} escaped={err}")

go("observe.events=null", "single.observe", "events")
go("observe.conversions=null", "single.observe", "conversions")
go("relation.relations[].values=null", "single.relation", "values", nested="relations")
go("relation.relations[].bindings=null", "single.relation", "bindings", nested="relations")
go("reply.conditions=null", "single.reply", "conditions")
go("reply.answers=null", "single.reply", "answers")
