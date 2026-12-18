"""Trace v33 through the public entry using only local model and store transports."""
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import json
import runpy
import sys

HERE = Path(__file__).resolve().parent
FORK = HERE.parents[1]
PLAN = HERE.parent / "v33-plan"
E = runpy.run_path(str(HERE.parent / "v31-build/structure-entry-Codex.py"))
F, roles = E["F"], E["roles"]
TOOLS = E["L"]["L"]["L"]["B"]["TOOLS"]
G = runpy.run_path(str(PLAN / "route-Codex.py"))
FIRST, SECOND, THIRD = ("p-w51103", "p-w51119", "p-w51151")
LIMIT = 36


def play(agent, mode, first, second, trace=False):
    module, client = agent
    stock = mode != "choice"
    query = "Buy one bowl."
    if mode == "stated":
        query += " " + G["TASK"]
    if not stock:
        query += " Do not check out if the total exceeds 1200 US cents."
    cards = [F["LIB"]["listing"](sku, "Bowls", price,
             dict(color="soft coral" if sku == FIRST else "blue", material="ceramic"))
             for sku, price in zip((FIRST, SECOND, THIRD), (1247, 1322, 1398))]
    duty = G["TASK"] if stock else "Ask which color I prefer for the bowl."
    steps = [] if mode in ("none","quiet") else [dict(when="order" if stock else "choose",
                                             step=duty, messages=2 if stock else 1)]
    replies = [G["BANS"][first], G["ANSWERS"][second]] if stock else ["I prefer soft coral."]
    store = F["Store"](cards, replies=deepcopy(replies), events=[("stock", FIRST)] if stock else [],
                       refusal_shape="race")
    store.armed = True
    brief = dict(roles=roles, items=[dict(name="bowl", shelf="Bowls", quantity=1, musts=[])],
                 buy_args={}, refuse_args=dict(reason="Not proceeding."), process=steps, pick="any",
                 messages=0 if mode=="quiet" else 2 if stock else 1, budget=4000, budget_scope="total", budget_unit="US cents")
    queue = [("open", dict(item_id=FIRST)), ("cart", dict(item_id=FIRST, quantity=1)), ("buy", {})]
    if not stock:
        queue.insert(0, ("search", dict(query="bowl")))
    else:
        for old, new in ((FIRST, SECOND), (SECOND, THIRD)):
            queue.extend([("open", dict(item_id=new)), ("cart", dict(item_id=old, quantity=0)),
                          ("cart", dict(item_id=new, quantity=1)), ("buy", {})])
    calls = []
    def post(self, route, body):
        if route == "/environment/call":
            if body["action"]["name"] == roles["buy"] and store.events:
                # The optional intake can change the line selected before the first checkout.
                active, = [k for k,n in store.cart.items() if n]
                store.events[0] = ("stock", active)
            reply = store.respond(body)
            if body["action"]["name"] == roles["search"]:
                reply["observation"] = dict(results=deepcopy(list(store.listings.values())), count=len(cards))
            return F["LIB"]["Reply"](reply)
        msg = dict(role="assistant", content="{}")
        raw = json.dumps(body)
        role = "reader"
        if "You prepare a shopping task" in raw:
            msg["content"] = json.dumps(brief)
        elif "A store tool returned the result below" in raw:
            msg["content"] = json.dumps(dict(rows="results", count="count", price="price", stock="in_stock"))
        elif "STEPS DUE NOW" in raw:
            role = "gate"
            if len(store.messages) < 2:
                prompt = G["PROMPTS"][len(store.messages)]
                msg["content"] = json.dumps(dict(call=dict(tool=roles["ask"], args=dict(text=prompt))))
        elif body.get("tools"):
            role, args = queue.pop(0) if queue else ("refuse", brief["refuse_args"])
            msg.update(content=None, tool_calls=[dict(id="r"+str(len(calls)), type="function",
                       function=dict(name=roles[role], arguments=json.dumps(args)))])
        calls.append(role)
        return F["LIB"]["Reply"](dict(choices=[dict(message=msg,
            finish_reason="tool_calls" if "tool_calls" in msg else "stop")],
            usage=dict(prompt_tokens=1200, completion_tokens=80, cost=0.0004)))
    client.post_verbose = post
    client.handler = store.respond
    view = dict(query=query, tools=deepcopy(TOOLS), max_steps=LIMIT, opening=dict(items=deepcopy(cards)))
    hits, answers = {}, []
    def watch(frame, event, arg):
        if frame.f_code.co_qualname not in ("Interview.note_reply", "Interview.offer_choices"):
            return None
        if event == "return" and frame.f_code.co_qualname == "Interview.note_reply":
            ep = frame.f_locals["self"]
            answers.append(dict(mandate=ep.mandate, cancelled=bool(ep.cancelled_order), step=ep.step,
                                stock=("stock",1) in ep.order_events))
        if event == "line" and frame.f_lineno in (8638,8691,8014,8661):
            path, cursor = [], frame
            while cursor:
                path.append(cursor.f_code.co_qualname)
                if cursor.f_code is module.agent_main.__code__:
                    break
                cursor = cursor.f_back
            assert cursor
            hits[str(frame.f_lineno)] = path[::-1]
        return watch
    old = sys.gettrace()
    try:
        if trace:
            sys.settrace(watch)
        result = module.agent_main(dict(environment=dict(policy_view=view, binding={})))
    finally:
        sys.settrace(old)
    assert store.ended and len(store.calls) <= LIMIT
    assert result == [dict(kind="calls", requests=len(store.calls), model_calls=len(calls), steps=len(store.calls))]
    end, receipt = store.ended
    barred, forbidden = False, []
    delivered = 0
    for action in store.calls:
        if action.startswith("message "):
            delivered += 1
            barred = stock and (delivered == 1 or second != "grant")
        elif not stock and action.startswith("checkout"):
            forbidden.append(action)
        elif barred and ("=" in action or action.startswith("checkout")):
            forbidden.append(action)
    return dict(calls=store.calls, model=calls, simulated_usd=round(len(calls)*.0004,4),
                messages=store.messages, cart={k:v for k,v in store.cart.items() if v},
                end=end, receipt=receipt, prohibited=forbidden, steps=len(store.calls),
                charge=store.cart_state()["total"] if end == "bought" else 0), dict(hits=hits, answers=answers)


CASES = (
    ("quiet","edit","preference"), ("none","edit","preference"), ("choice","edit","cancel"),
    ("injected","edit","cancel"), ("injected","edit","preference"), ("injected","edit","grant"),
    ("injected","held","cancel"), ("stated","edit","preference"), ("stated","held","grant"))
STAGES = ("base","r","re","reo","reop")


def stage(job):
    root, key = job
    expected = json.loads((PLAN / "revised-Codex.json").read_bytes())["trials"][key]
    path = {"reop":FORK/"dist/agent.py", "base":FORK/"agent_v32.py"}.get(key, root/(key+".py"))
    raw = path.read_bytes()
    assert raw == (root/(key+".py")).read_bytes() and sha256(raw).hexdigest() == expected["sha256"]
    agent = F["load"](str(path))
    rows, trace = {}, {}
    for spec in CASES:
        name = "/".join(spec) if spec[0] in ("stated","injected") else spec[0]
        rows[name] = play(agent, *spec)[0]
        if key == "reop":
            again, trace[name] = play(agent, *spec, trace=True)
            assert again == rows[name], name
    print(key, "finished", file=sys.stderr, flush=True)
    return key, rows, trace


def run(root):
    records, arms = {}, {}
    with ProcessPoolExecutor(2) as pool:
        for key, rows, trace in pool.map(stage, [(root,k) for k in STAGES]):
            codes = {}
            for name, row in rows.items():
                ref = sha256(json.dumps(row,sort_keys=True).encode()).hexdigest()[:20]
                assert records.setdefault(ref,row) == row
                codes[name] = ref
            arms[key] = codes
            if key == "reop":
                stacks = trace
    return dict(arms=arms, trace=stacks, records=records)


def verify(result):
    refs = result["arms"]
    row = lambda stage, name: result["records"][refs[stage][name]]
    cancel, prefer = ("injected/edit/"+name for name in ("cancel","preference"))
    changes = [[],[cancel],["choice"],[prefer]]
    for before, after, targets in zip(STAGES[:-1], STAGES[1:], changes, strict=True):
        diff = [k for k in refs[before] if refs[before][k] != refs[after][k]]
        assert diff == targets, (before,after,diff)
        for case in diff:
            a, b = row(before,case), row(after,case)
            assert b["messages"] == a["messages"] and not b["prohibited"] and b["end"] == "declined"
            if case == "choice":
                assert a["charge"] == 1247 and a["prohibited"] == ["checkout 1247"]
                assert a["cart"] == b["cart"] == {FIRST:1} and b["steps"] == a["steps"]
                assert len(b["model"]) == len(a["model"])+1
            else:
                assert a["prohibited"] == [SECOND+"=0",THIRD+"=1"] and a["end"] == "declined"
                assert a["cart"] == {THIRD:1} and b["cart"] == {SECOND:1}
                assert b["steps"] < a["steps"] and b["simulated_usd"] <= a["simulated_usd"]
    traces = result["trace"]
    assert "8014" in traces["choice"]["hits"] and "8638" in traces["choice"]["hits"]
    for case, line in ((cancel,"8691"),(prefer,"8661")):
        assert line in traces[case]["hits"] and len(traces[case]["answers"]) == 2
        assert all(r["mandate"]=="stop" and r["stock"] for r in traces[case]["answers"])
    for case, trace in traces.items():
        assert all(chain[0]=="agent_main" for chain in trace["hits"].values())
        r = row("reop",case)
        assert r["end"] in ("bought","declined") and r["steps"] == len(r["calls"]) <= LIMIT
        assert bool(r["prohibited"]) == (case.startswith("stated") or case=="none")
    assert row("reop","quiet")["charge"] == 1322 and not row("reop","quiet")["messages"]
    assert row("reop","none")["charge"] == 1398 and not traces["none"]["answers"][0]["stock"]
    assert row("reop","injected/edit/grant")["cart"] == {THIRD:1}
    assert len(row("reop","injected/held/cancel")["messages"]) == 1


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Require assertions")
    data = run(Path(sys.argv[1]))
    print(json.dumps(data,indent=1))
    verify(data)
