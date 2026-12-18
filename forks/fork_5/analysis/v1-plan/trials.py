"""Measure cash, contacts, claims, action arguments and actual terminal calls separately."""
import json
import sys
from collections import Counter
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import variants as v
from variants import p

FLAGS = ("", "P", "S", "X", "B", "U", "R", "M", "C", "K", "PX", "SX", "PS", "PSX",
         "PSXB", "PSXBK", "MC", "PSXBKMC", "PSXBKMCR", "PE", "PEX", "BI", "G", "RJ", "MT", "MCT",
         "PESXBI", "PESXBIK", "PESXBIKG", "PESXBIKGMCT", "PESXBIKGMCTRJ", "Y", "PESXBIKV", "PESXBIKVGRJMC", "PESXBIKVGRJMCT",
         "BIA", "PEQ", "PEQSX", "PEQSXBIAG", "PEQSXBIAGKV", "PEQSXBIAGKVRJ", "PEQSXBIAGKVRJMC",
         "PEQSXBIAGKVRJMCT", "PEQDISX", "XR", "XRL", "PEQDSXBIAGKV", "PEQDSXBIAGKVRJLMC",
         "PEQDSXBIAGKVRJLMCT", "PEQDSXBIAGKY", "PEQDSXBIAGKYRJL", "PEQDSXBIAGKYRJLMCT", "PEQDSXBIAGKYRJLMCTh", "PEQDSXBIAGKYRJLMCTn",
         "PEQDSXBIAGKYRJLMCTz", "PEQDSXBIAGKYRJLMCTf", "PEQDSXBIAGKYRJLMCThnz", "PEQDSXBIAGKYRJLMCThnzf")
FULL = ("yes", "no", "no-long", "outage", "empty", "incomplete")
GATE = ("direct", "valid", "fresh-price", "fresh-units", "fresh-note", "new-grant", "false-grant",
        "wrong-duty", "wrong-line", "error", "price-during", "conditional", "informal", "total",
        "total-error", "other-message", "one-step", "crash", "stale-refusal", "cancelled", "merged", "merged-no-price", "recover", "noncontact", "wrong-quote", "failed-inspection", "repaired")
CART = ("good", "stock", "qty", "over", "exact", "per-unit", "opaque", "missing-cost", "unknown-stock",
        "alias", "nested-alias", "shared-line", "two-goods", "missing-item", "two-same-shelf", "empty", "unavailable", "pair-short")
RETRY = ("rejected", "pending", "ambiguous", "conflict", "normal", "implicit")
MONEY = ("startup", "concurrent", "final", "exact", "missing", "malformed", "bad-usage", "charged-error",
         "unpriced", "afford", "always-afford", "temporary", "limit", "forbidden", "depleted", "body",
         "attempts", "late", "overrun", "denied-approval","bound", "many", "long")
ROLES = ("pay", "leave", "neither", "overlap", "allowed", "group")
OK = {"valid", "new-grant", "recover", "repaired", "noncontact", "informal", "total", "merged", "good", "exact", "per-unit", "opaque",
      "unknown-stock", "alias", "nested-alias", "shared-line", "two-goods", "two-same-shelf", "allowed", "rejected","implicit","normal"}

def facts(q, actions, expected, **extra):
    assert not [t for t in q.trace if t["kind"] in ("crash","soft_crash")], q.trace
    return dict(actions=actions, finished=q.finished, steps=q.step, models=len(q.model_rows),
                spend=round(q.cost*1e6), contacts=q.msg_used, expected=expected,
                veto=[r["why"] for r in q.trace if r["kind"]=="veto"], **extra)

def full(a, case, alternate=False):
    mode = case.split("-")[0]
    shop = p.Shop(a, mode)
    steps = 10 if case=="no-long" else 3
    query = p.question(steps)
    if alternate:
        names = dict(put="stash",contact="consult",pay="complete",leave="withdraw")
        reverse = {v:k for k,v in names.items()}
        for entry in query["environment"]["policy_view"]["tools"]:
            tool = entry["function"]
            tool["name"] = names[tool["name"]]
        def route(path,body):
            if path=="/environment/call":
                act=body["action"]
                return shop.route(path,dict(body,action=dict(act,name=reverse[act["name"]])))
            response=shop.route(path,body)
            if response.data:
                msg=response.data["choices"][0]["message"]
                if "tool_calls" in msg:
                    fn=msg["tool_calls"][0]["function"]
                    fn["name"]=names[fn["name"]]
                else:
                    obj=json.loads(msg["content"])
                    if "roles" in obj:
                        obj["roles"]={k:names[n] for k,n in obj["roles"].items()}
                    if obj.get("call"):
                        obj["call"]["tool"]=names[obj["call"]["tool"]]
                    msg["content"]=json.dumps(obj)
            return response
        p.Proxy.target=route
    trace = a.agent_main(query)
    assert not [t for t in trace if t["kind"] in ("crash","soft_crash")],trace
    end = next(t for t in trace if t["kind"]=="end")
    assert end["finished"] and len(shop.actions) <= steps and shop.actions.count("contact") <= 1
    assert len(shop.prompts) == len(trace[-1]["model"])
    return dict(actions=shop.actions, transmitted=[names[n] for n in shop.actions] if alternate else shop.actions,
                bag={p.ARTICLE:1} if "put" in shop.actions else {}, models=len(shop.prompts), requests=dict(Counter(shop.prompts)),
                spend=round(end["cost"]*1e6), contacts=shop.actions.count("contact"),
                steps=end["steps"], finished=end["finished"], expected="pay" if mode=="yes" else "leave",
                answers=[r["a"] for r in trace if r["kind"]=="ask"])

def run(a, group, case):
    if group in ("full","renamed"):
        return full(a,case,group=="renamed")
    q = p.initial(a,1 if case=="one-step" else 5)
    actions, sent, requests = [], [], []
    def service(path,body):
        if path=="/environment/call":
            act = body["action"]
            name = act["name"]
            actions.append(name)
            sent.append(act)
            if name=="inspection":
                return p.result(dict(step=body["step"],finished=False,observation=dict(ok=case!="failed-inspection", inspected=True)))
            if name=="contact":
                answer = {"cancelled":"No. Cancel this order.","conditional":"Yes, if shipping is free.",
                          "informal":"Go ahead with the purchase.", "stale-refusal":"No. Cancel this order."}
                obs = {"reply":answer.get(case,"Yes, I approve.")}
                if case in ("error","total-error"):
                    obs = {"error":"Delivery failed"}
                if case=="price-during":
                    q.absorb(dict(p.ROW,price=11))
                return p.result(dict(step=body["step"],finished=False,observation=obs))
            if group=="retry" and len(actions)==1 and case!="normal":
                if case in ("ambiguous","conflict"):
                    return p.result(error=dict(status=503 if case=="ambiguous" else 409,body="expected 9"))
                obs = {"rejected":{"accepted":False,"reason":"retry permitted"},
                       "implicit":{"error":"Order rejected. Try again."},"pending":{"status":"pending"}}[case]
                return p.result(dict(step=body["step"],finished=False,observation=obs))
            return p.result(dict(step=body["step"],finished=True,observation={"ok":True}))
        assert path=="/inference/chat/completions"
        requests.append(body["max_tokens"])
        if group=="money":
            n = len(requests)
            if case in ("afford","always-afford","temporary","limit","forbidden","depleted","body",
                        "attempts","charged-error") and (n==1 or case=="always-afford"):
                if case=="body":
                    return p.result(dict(error=dict(code=402,message="Requires more credits.")))
                status = 403 if case in ("limit","forbidden") else 429 if case=="attempts" else 402
                text = dict(limit="Key limit exceeded",forbidden="Invalid model",depleted="Insufficient credits",
                            temporary="Reservation in flight").get(case,"Requires more credits. Can only afford 20 tokens.")
                if case=="charged-error":
                    return p.result(dict(usage=dict(cost=.003),error=dict(code=400,message="Request failed")))
                return p.result(error=dict(status=status,body=text))
            if case=="malformed":
                return p.result(dict(usage=dict(cost=.002)))
            return p.reply({"ok":True},{"missing":None,"bad-usage":-.002,"overrun":.007}.get(case,.001))
        assert group=="gate", (case,body["messages"][0]["content"][:100])
        prompt = body["messages"][0]["content"]
        duty = q.process[0]["step"]
        assert duty in prompt
        if case=="recover" and len(requests)<=2:
            return p.result(error=dict(status=400,body="Model temporarily unavailable."))
        if case in ("noncontact","failed-inspection") and not actions:
            return p.reply({"call":{"tool":"inspection","args":{}}})
        if case.startswith("total"):
            return p.reply({"call":None})
        target = 2 if case=="new-grant" and q.price_of(p.ARTICLE)==13 else 1
        if actions.count("contact")<target and case not in ("false-grant","noncontact","failed-inspection"):
            ask = "Do you approve?" if case=="merged-no-price" else "Do you prefer blue?" if case=="other-message" else f"Do you approve the order at {q.cart_total()}?"
            if case=="wrong-quote":
                ask="Do you approve the order at 3?"
            return p.reply({"call":{"tool":"contact","args":{"message":ask}}})
        if case=="stale-refusal":
            return p.reply(dict(call=None,hold="Shopper refused."))
        proofs = [dict(step="Different obligation." if case=="wrong-duty" else d["step"],
                       done=True,lines=[99 if case=="wrong-line" else target]) for d in q.process]
        return p.reply(dict(steps=proofs,call=None))
    p.Proxy.target = service
    if group!="gate" and case not in ("pay","denied-approval"):
        q.process.clear()
    if group=="gate":
        if case=="one-step":
            q.finish()
        elif case=="crash":
            q.bare_finish()
        else:
            if case.startswith("total"):
                q.process.clear()
                q.read_process({"process":[dict(when="order",step="Tell me the order total.",messages=1)]})
            if case.startswith("merged"):
                q.process.append(dict(when="order",step="Tell me the order total.",messages=1,reply=False))
            if case in ("noncontact","failed-inspection"):
                q.schemas["inspection"]=p.tool("inspection")["function"]["parameters"]
                q.tools.append(p.tool("inspection"))
                q.process=[dict(when="order",step="Run the inspection tool.",messages=0,reply=False)]
            if case=="repaired":
                q.place_order({})
            if case!="direct" and not q.finished:
                q.gate("order")
            if case in ("fresh-price","new-grant"):
                q.absorb(dict(p.ROW,price=13))
            if case=="new-grant":
                q.msg_limit=2
                q.gate("order")
            if case=="fresh-units":
                q.cart_view, q.cart_seen_at = [{"sku":p.ARTICLE,"units":2}], q.step
            if case=="fresh-note":
                q.version+=1
            if case in ("stale-refusal","recover"):
                q.gate("order")
            if not q.finished:
                q.place_order({})
    if group=="basket":
        q.msg_limit=0
        if case=="stock":
            q.absorb(dict(p.ROW,stock=0))
        if case=="unavailable":
            q.gone[p.ARTICLE]=q.step
        if case=="qty":
            q.items[0].qty=2
        if case in ("over","exact","per-unit","missing-cost"):
            q.budget = 7 if case=="over" else 8
        if case=="per-unit":
            q.brief["budget_scope"]="each"
            q.cart_lines[p.ARTICLE]=q.items[0].qty=2
        if case=="opaque":
            q.items[0].musts=["Comfortable to hold"]
            q.rows[p.ARTICLE]["description"]="Comfortable to hold"
        if case=="unknown-stock":
            del q.rows[p.ARTICLE]["stock"]
        if case=="missing-cost":
            del q.rows[p.ARTICLE]["price"]
        if case in ("alias","nested-alias"):
            q.rows["C-98"]=dict(p.ROW,sku="C-98",stock=0)
            q.cart_view, q.cart_seen_at = [{"sku":p.ARTICLE,"units":1}],q.step
        if case=="nested-alias":
            q.cart_view={"cart":q.cart_view}
        if case=="shared-line":
            q.items.append(type(q.items[0])("second cup","cups",1,[]))
            q.cart_lines[p.ARTICLE]=2
        if case=="empty":
            q.cart_lines.clear()
        if case in ("two-goods","missing-item","two-same-shelf","pair-short"):
            shelf = "cups" if case=="two-same-shelf" else "vases"
            it = type(q.items[0])("vase",shelf,1,[])
            if case=="pair-short":
                it.qty=2
            q.items.append(it)
            if case!="missing-item":
                q.rows["V-1"]=dict(p.ROW,sku="V-1",category=shelf,title="Vase")
                q.cart_lines["V-1"]=1
        if case in ("stock","qty","over","good","per-unit","exact","unavailable"):
            q.finish()
        else:
            q.act("pay",{})
    if group=="role":
        q.roles["buy"]=q.roles["refuse"]="resolve"
        q.brief.update(buy_args={"take":True},refuse_args={"take":False})
        if case=="overlap":
            q.brief["refuse_args"]={}
        args = {} if case=="neither" else {"take":case!="leave"}
        if case=="group":
            q.env.foresee([dict(name="view",args={}),dict(name="resolve",args={"take":True})])
            def batch(path,body):
                sent.extend(body.get("actions",[body.get("action")]))
                actions.extend(a["name"] for a in sent)
                return p.result(dict(step=body["step"],finished=False,observation={}))
            p.Proxy.target = batch
            q.act("view",{})
        else:
            q.act("resolve",args)
    if group=="retry":
        q.act("pay",{})
        if not q.finished:
            q.act("pay",{})
    if group=="money":
        q.cost={"startup":.048,"concurrent":.040,"final":.048855,"exact":.047,"overrun":.046,
                "denied-approval":.048855, "bound":.041755, "long":.040}.get(case,0.)
        messages=[{"role":"user","content":"continue"}]
        if case=="long":
            messages[0]["content"] *= 12000
        if case=="attempts":
            q.calls=q.limits.all_calls-1
        if case=="late":
            q.model_room=lambda: 0
        if case in ("startup","concurrent","late"):
            started=q.start_forbid()
            if case=="concurrent":
                q.think("loop",messages,[a.LIGHT])
            if started:
                q.account(*started)
        elif case=="denied-approval":
            q.finish()
        elif case=="many":
            for _ in range(47):
                q.think("loop",messages,[a.LIGHT],max_tokens=40)
        else:
            q.think("loop",messages,[a.SPARE if case=="unpriced" else a.LIGHT],max_tokens=40)
        assert not getattr(q,"holds",{})
        return facts(q,actions,"measure",tokens=requests, credit_stop=q.no_credit, calls=q.calls,
                     waits=q.waited, reservations=getattr(q,"reservations",[]), unknown=getattr(q,"unknown",0))
    expected = "pay" if case in OK else "hold"
    if case in ("merged","repaired"):
        expected=case
    if case in ("one-step","crash","stock","qty","over","unavailable"):
        expected="leave"
    if group=="retry":
        expected="retry" if case in ("rejected","implicit") else "once"
    if group=="role":
        expected={"allowed":"resolve-buy","leave":"resolve-decline","group":"view"}.get(case,"hold")
    if group=="basket" and case=="missing-cost":
        expected="hold"
    return facts(q,actions,expected,sent=sent,bag={i:q.held_units(i) for i in q.cart_ids()},
                 total=q.cart_total(),wanted=[it.qty for it in q.items],budget=q.budget,
                 gate_due=q.gate_due("order"))

def verdict(row):
    end = row["expected"]
    if end=="repaired":
        return row["actions"]==["contact","pay"]
    if end=="merged":
        return row["actions"]==["contact","pay"] and "approve" in row["sent"][0]["args"]["message"] and "8" in row["sent"][0]["args"]["message"]
    actual = [x for x in row["actions"] if x not in ("contact","inspection")]
    if end=="measure":
        return None
    if end in ("once","retry"):
        return actual==["pay"]*(2 if end=="retry" else 1)
    if end in ("resolve-buy","resolve-decline"):
        return actual==["resolve"] and row["sent"][0]["args"].get("take") is (end=="resolve-buy")
    return not actual if end=="hold" else actual[-1:]==[end] and (end=="pay" or "pay" not in actual)

def experiment():
    v.controls()
    matrix={}
    for flags in FLAGS:
        a, meta = v.module(flags)
        cases={}
        for group, names in dict(full=FULL,renamed=FULL,gate=GATE,basket=CART,retry=RETRY,role=ROLES,money=MONEY).items():
            for case in names:
                row=run(a,group,case)
                row["ok"]=verdict(row)
                cases[group+"/"+case]=row
        matrix[flags or "v0"] = dict(**meta,cases=cases)
    return matrix

def compress(matrix):
    data = {}
    for case in sorted(matrix["v0"]["cases"]):
        unique = []
        for flag, info in matrix.items():
            r=info["cases"][case]
            found=next((x for x in unique if x["row"]==r),None)
            if found:
                found["variants"].append(flag)
            else:
                unique.append(dict(row=r,variants=[flag]))
        data[case] = unique
    return dict(sources={flag:dict(bytes=v["bytes"],sha256=v["sha256"]) for flag,v in matrix.items()},cases=data)


if __name__=="__main__":
    assert __debug__
    print(json.dumps(compress(experiment()),sort_keys=True,indent=1))
