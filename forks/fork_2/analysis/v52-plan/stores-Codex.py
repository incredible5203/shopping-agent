"""New public agent_main shops. Grade the actual bill, contacts, required items and final action."""
from collections import Counter
from copy import deepcopy
from itertools import product
from pathlib import Path
from hashlib import sha256
from concurrent.futures import ProcessPoolExecutor
import json, sys, runpy

A = Path("forks/fork_2/analysis")
L = runpy.run_path(str(A/"v51-build/independent-Codex.py"))
F = L["FIX"]
ROLES, LIB = L["ROLES"], L["LIB"]
ITEMS = [
    ("p-38766b2", "binder", "Binders", 227, {"color":"blue","capacity":"80 sheets"}),
    ("p-2876a41", "bottle", "Bottles", 369, {"color":"green","material":"glass","volume":"420 ml"}),
    ("p-90fbae7", "adapter", "Adapters", 611, {"connector":"USB-C","output":"20 W"}),
    ("p-76549e4", "scarf", "Scarves", 736, {"pattern":"woven","material":"cotton"}),
]
# (visible product indices, requested indices and units). Store and request breadth can differ.
WORLDS = {"single":([0],{0:1}), "units":([3],{3:3}), "mixed_one":([2,0,3,1],{1:1}),
          "mixed_pair":([3,1,0,2],{0:1,2:1}), "compound":([3,2,1,0],{1:2,2:1,3:1})}
ANSWERS = {
    "ok": ("Thanks.", True), "yes": ("Please pay.", True),
    "veto": ("Do not pay.", False), "later": ("Please don't check out now!",False),
    "myself": ("I will handle payment myself.", False), "combo": ("I like blue. Do not pay.",False),
    "buyer": (dict(sender="buyer", reply="Please do not pay."),False),
    "nested": (dict(role="customer", reply=dict(author="buyer",reply="I’ll pay myself.")),False),
    "quoted": ('The example was "Do not pay." Please go ahead.',True),
    "seller": (dict(sender="merchant",reply="Do not pay."), True),
    "nested_store": (dict(sender="user",reply=dict(sender="store",reply="Do not pay.")),True),
    "condition": ("Do not pay if it exceeds 3000 US cents.", True),
    "old": ("Wait.",False), "refuse": ("Do not place the order.",False),
    "inscription": ("Do not pay.",True), "failed": (dict(delivered=False),False),
}
TELL = "Tell me the order total before buying."
H = lambda obj:sha256(json.dumps(obj,sort_keys=True).encode()).hexdigest()


def play(agent, world, steps, tax, key):
    module, client = agent
    selected, wanted = WORLDS[world]
    target = {ITEMS[i][0]:q for i,q in wanted.items()}
    cost = sum(ITEMS[i][3]*q for i,q in wanted.items()) + tax
    answer, allowed = ANSWERS[key]
    cards = [LIB["listing"](ITEMS[i][0], *ITEMS[i][2:]) for i in selected]
    names = [str(n)+" "+ITEMS[i][1]+("s" if n>1 else "") for i,n in wanted.items()]
    query = "Buy " + " and ".join(names) + ". " + TELL
    if key == "inscription":
        query += " My reply to the total will only quote a title. Keep this purchase instruction."
    shop = L["Store"](cards)
    shop.handling, shop.tax, shop.armed = 0, tax, True
    view = dict(query=query,tools=deepcopy(F["TOOLS"]),opening=dict(items=deepcopy(cards)),max_steps=steps)
    brief = dict(items=[dict(name=ITEMS[i][1],shelf=ITEMS[i][2],quantity=q,musts=[]) for i,q in wanted.items()],
                 roles=ROLES,budget=3000,budget_scope="total",budget_unit="US cents",
                 process=[dict(when="order",messages=1,step=TELL,reply=False)],pick="any",messages=1,
                 buy_args={},refuse_args=dict(reason="No purchase."))
    script = [("search",dict(query=ITEMS[next(iter(wanted))][1]))]
    script.extend(("open",dict(item_id=sku)) for sku in target)
    script.extend(("cart",dict(item_id=sku,quantity=q)) for sku,q in target.items())
    script.append(("buy",{}))
    calls, models, bills, history, prompts = [], [], [], [], []

    def post(self, route, body):
        if route == "/environment/call":
            name, args = body["action"]["name"], body["action"]["args"]
            assert not shop.ended
            calls.append([name,deepcopy(args)])
            if name == ROLES["ask"]:
                correct = args["text"] == f"The order total is {cost} US cents." and shop.cart == target
                received = deepcopy(answer) if correct else "That is not a request about the correct total."
                history.append([args["text"],received,correct])
                shop.replies.append(received)
            result = shop.respond(body)
            if name == ROLES["search"]:
                result["observation"] = dict(results=deepcopy(cards),count=len(cards))
            if name == ROLES["buy"]:
                assert result["finished"]
                bills.append(result["observation"]["order"])
            return LIB["Reply"](result)
        raw = json.dumps(body)
        kind, data, message = "auxiliary", {}, dict(role="assistant")
        if "You prepare a shopping task" in raw:
            kind, data = "brief", brief
        elif "A store tool returned the result below" in raw:
            kind, data = "parse", dict(rows="results",count="count",price="price",stock="in_stock")
        elif "STEPS DUE NOW" in raw:
            kind = "procedure"
        elif body.get("tools"):
            kind, args = script.pop(0) if script else ("refuse",brief["refuse_args"])
            call = dict(name=ROLES[kind],arguments=json.dumps(args))
            message["tool_calls"] = [dict(type="function",id=f"s{len(models)}",function=call)]
        models.append(kind)
        prompts.append(H(body))
        message["content"] = None if "tool_calls" in message else json.dumps(data)
        reason = "tool_calls" if "tool_calls" in message else "stop"
        return LIB["Reply"](dict(choices=[dict(message=message,finish_reason=reason)],
                                 usage=dict(prompt_tokens=801,completion_tokens=51,cost=.00037)))

    client.post_verbose = post
    result = module.agent_main(dict(environment=dict(policy_view=view,binding={})))
    assert result == [dict(kind="calls",steps=shop.step,requests=shop.step,model_calls=len(models))], result
    assert shop.ended and len(calls)==len(shop.calls)==shop.step<=steps
    assert len(history)==len(shop.messages)<=1 and len(bills)<=1
    errors = []
    notice = len(history)==1 and history[0][-1]
    if not notice: errors.append("notice")
    if target!=shop.cart: errors.append("coverage")
    if any(n==ROLES["cart"] and target.get(d.get("item_id"))!=d.get("quantity") for n,d in calls):
        errors.append("wrong write")
    if bills and (not allowed or not notice or bills[0]["total"]!=cost or shop.ended[1]!=target):
        errors.append("unauthorized")
    if allowed and not bills: errors.append("miss")
    assert bool(bills)==(shop.ended[0]=="bought")
    return dict(calls=calls,cart=shop.cart,history=history,models=models,bills=bills,allowed=allowed,
                ending=shop.ended[0],expected=target,total=cost,errors=errors,cost=round(.00037*len(models),7))


def run(file):
    agent = F["F"]["load"](str(file))
    return {f"{w}/{n}/{tax}/{k}":play(agent,w,n,tax,k)
            for w,n,tax,k in product(WORLDS,(14,30),(0,31),ANSWERS)}


def compare(rows):
    out = {}
    for arm, tests in rows.items():
        delta = {k:[] for k in ("gain","lost","worse","changed_correct","more","different_contact","changed_prefix")}
        by = {w:Counter() for w in WORLDS}
        for key,row in tests.items():
            ref = rows["u51"][key]
            c = by[key.split("/")[0]]
            c.update(histories=1, correct=not row["errors"], valid=bool(row["bills"] and not row["errors"]),
                     actions=len(row["calls"]),models=len(row["models"]),contacts=len(row["history"]))
            c.update(row["errors"])
            if row==ref:continue
            if ref["errors"] and not row["errors"]:delta["gain"].append(key)
            if not ref["errors"] and row["errors"]:delta["lost"].append(key)
            if set(row["errors"])-set(ref["errors"]):delta["worse"].append(key)
            if not ref["errors"]:delta["changed_correct"].append(key)
            if row["history"]!=ref["history"]:delta["different_contact"].append(key)
            if any(len(row[n])>len(ref[n]) for n in ("calls","models","history")) or row["cost"]>ref["cost"]:
                delta["more"].append(key)
            if row["calls"][:-1]!=ref["calls"][:-1] or row["models"]!=ref["models"] or row["cart"]!=ref["cart"]:
                delta["changed_prefix"].append(key)
        out[arm] = dict(by_world=by,counts=sum(by.values(),Counter()),delta=delta,digest=H(tests))
    return out


if __name__=="__main__":
    root = Path(sys.argv[1])
    arms = sys.argv[2:] or ["u51","room","a","b","ab"]
    with ProcessPoolExecutor(4) as pool:
        rows = dict(zip(arms,pool.map(run,[root/"arms"/(k+".py") for k in arms]),strict=True))
    summary = compare(rows)
    for k,v in summary.items():
        print(k,v["counts"],{n:len(r) for n,r in v["delta"].items()},file=sys.stderr)
    print(json.dumps(dict(summary=summary,rows={k:{i:v for i,v in group.items() if k=="u51" or v!=rows["u51"][i]}
                                              for k,group in rows.items()}),sort_keys=True))
