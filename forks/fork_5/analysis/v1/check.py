"""Offline behavior checks for the exact fork under test. Proxy traffic stays in this process."""
import ast
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys
from types import ModuleType, SimpleNamespace

HERE = Path(__file__).resolve().parent
FORK = HERE.parents[1]
sys.path.insert(0,str(HERE.parent/"v1-plan"))
import trials, challenges, variants
from variants import p

def load(path):
    src=path.read_bytes()
    assert path.parent==FORK and not path.is_symlink() and path.name in ("agent.py","agent_v1.py")
    assert len(src)<900000
    a=ModuleType("candidate")
    exec(compile(src,"<candidate>","exec"),vars(a))
    a.time=SimpleNamespace(monotonic=lambda:0.0,sleep=lambda n:None)
    a.random=SimpleNamespace(random=lambda:.5)
    assert {a.LIGHT,a.HEAVY,a.SPARE} <= set(json.loads((HERE/"allowlist.json").read_bytes())["models"])
    return a

def matrix(a):
    rows={}
    for group,names in dict(full=trials.FULL,renamed=trials.FULL,gate=trials.GATE,basket=trials.CART,
                            role=trials.ROLES,retry=trials.RETRY,money=trials.MONEY).items():
        for case in names:
            r=trials.run(a,group,case)
            if group=="money":
                assert r["credit_stop"]==(case in ("limit","depleted","body")),case
                assert r["calls"]<=60 and r["models"]==len(r["tokens"])
                assert 0<=r["spend"]+r["unknown"]<=48855,case
                del r["reservations"]
                if case in ("attempts","concurrent","depleted","limit","body"):
                    assert r["models"]==1,case
                if case in ("final","startup","long","late","denied-approval","overrun"):
                    assert not r["models"],case
                if case in ("missing","bad-usage"):
                    assert r["unknown"]>0 and r["spend"]==0
                if case in ("afford","always-afford"):
                    assert r["tokens"]==[40,20] and not r["waits"]
                if case=="denied-approval":
                    assert r["actions"]==["leave"] and r["finished"]
                if case=="unpriced":
                    assert r["models"]==1 and a.SPARE in json.loads((HERE/"allowlist.json").read_bytes())["models"]
                if case=="temporary":
                    assert r["tokens"]==[40,40]
                if case in ("malformed","charged-error"):
                    assert r["spend"]=={"malformed":4000,"charged-error":3000}[case]
            else:
                assert trials.verdict(r),(group,case,r)
            rows[group+"/"+case]=r
    previous=json.loads((HERE.parent/"v1-plan/matrix.json").read_bytes())
    assert len(rows)==92 and rows.keys()==previous["cases"].keys()
    for key in ("full","renamed"):
        for case in trials.FULL:
            k=key+"/"+case
            control=next(x["row"] for x in previous["cases"][k] if "v0" in x["variants"])
            current=rows[k]
            assert current["finished"] and current["bag"]==control["bag"]
            assert current["contacts"]<=control["contacts"] and current["steps"]<=control["steps"]
            assert current["models"]<=control["models"]+1
    return rows

def extra(a):
    output={}
    for case,expected in {"different-grant":["contact","pay"],"different-currency":["contact"],
                          "crossed":[], "balanced-wrong":[], "two-valid":["pay"],
                          "uncertain-exit":["pay"],"meter-surprise":[]}.items():
        r=challenges.run(a,case)
        assert [x["name"] for x in r["actions"]]==expected,(case,r)
        assert r["spend"]<=48855 and (case!="uncertain-exit" or not r["finished"])
        del r["reservations"]
        output[case]=r
    return output

class Market:
    def __init__(self,a,case):
        self.a,self.case=a,case
        self.actions=[]
        self.question=p.question(10 if case in ("retry","pending","refusal","fallback","timeout","reject","review") else 3)
        self.plan=p.brief()
        view=self.question["environment"]["policy_view"]
        if case in ("de","wrong-amount","currency"):
            self.plan["budget_unit"]="USD"
            view["opening"]["results"][0]["currency"]="USD"
        if case=="missing-duty":
            self.plan["process"]=[]
        if case=="report":
            self.plan["process"]=[dict(when="order",step="Tell me the order total.",messages=1)]
            view["query"]="Buy one cup. Tell me the order total before paying. Contact me once."
        if case in ("merged","omission"):
            self.plan["process"].append(dict(when="order",step="Tell me the order total.",messages=1))
            view["query"]+=" Include the order total with the approval question."
        if case in ("inspect","failed-check"):
            self.plan["process"]=[dict(when="order",step="Run the inspection tool.",messages=0)]
            view["query"]="Buy one cup. Run the inspection tool before paying."
            view["tools"].append(p.tool("inspection"))
        if case in ("budget","fees","valid-limit","no-price"):
            self.plan["budget"]=7 if case=="budget" else 8
            view["query"]+=f" Spend at most {self.plan['budget']}."
        if case=="no-price":
            view["opening"]["results"][0].pop("price")
        if case=="two":
            self.plan["items"][0]["quantity"]=2
            view["query"]=view["query"].replace("one cup","two cups")
        if case in ("retry","pending","refusal","fallback","timeout","reject","plain","stop","unavailable","conflict"):
            self.plan.update(process=[],messages=0)
            view["query"]="Buy one cup. Do not contact me."
        if case=="unavailable":
            view["opening"]["results"][0]["stock"]=0
        if case=="conflict":
            self.plan["roles"]["refuse"]="pay"
        self.requests=[]
        p.Proxy.target=self.route

    def route(self,path,body):
        case=self.case
        if path=="/environment/call":
            assert "actions" not in body and body["step"]==len(self.actions)+1-int(case=="timeout" and any(act["name"]=="pay" for act in self.actions))
            act=body["action"]
            self.actions.append(act)
            name=act["name"]
            done=name in ("pay","leave")
            obs={"ok":True}
            if name=="put":
                line=act["args"].copy()
                if case=="short":
                    line["units"]=0
                if case=="extra":
                    line["units"]=2
                obs={"selection_lines":[line],"ok":True}
                if case in ("fees","valid-limit"):
                    obs.update(amount_due=10 if case=="fees" else 8)
                if case=="write-failed":
                    obs={"ok":False,"error":"Cart update failed."}
            if name=="contact":
                text=dict(de="Ja.",conditional="Yes, if the fee is waived.",cancel="No, cancel my order.",
                          pending_answer="I still need to decide.",korean="네.").get(case,"Yes, I approve.")
                obs={"reply":text}
                if case=="delivery-failed":
                    obs.update(status="undelivered")
            if name=="inspection":
                obs={"ok":case=="inspect","inspected":True}
            if name=="pay" and sum(x["name"]=="pay" for x in self.actions)==1:
                if case=="timeout":
                    return p.result(error={"status":503,"body":"Unavailable"})
                if case in ("pending","retry","refusal","reject","review"):
                    done=False
                    obs={"review":{"accepted":False},"retry":{"accepted":False},"pending":{"status":"pending"},
                         "refusal":{"refusal":["Please try again."]},"reject":{"error":"Order rejected. Try again."}}[case]
            return p.result(dict(step=body["step"],finished=done,observation=obs))
        assert path=="/inference/chat/completions"
        text=body["messages"][0]["content"]
        if isinstance(text,list):
            text="".join(b.get("text","") for b in text)
        names=[x["name"] for x in self.actions]
        if body.get("tools"):
            self.requests.append("driver")
            if "put" in names:
                if case=="review" and "pay" not in names:
                    return p.reply(dict(tool_calls=[dict(id="pay",type="function",
                                        function=dict(name="pay",arguments="{}"))]))
                return p.reply({})
            args={"sku":p.ARTICLE,"units":2 if case=="two" else 1}
            return p.reply(dict(tool_calls=[dict(id="add",type="function",
                                function=dict(name="put",arguments=json.dumps(args)))]))
        if text.startswith(self.a.FORBID):
            self.requests.append("forbid")
            return p.reply({"forbidden":[]})
        if text.startswith(self.a.BRIEF):
            self.requests.append("brief")
            if case=="transient" and self.requests.count("brief")==1:
                return p.result(error=dict(status=402,body="Can only afford 1600 tokens."))
            return p.reply(self.plan)
        if "STEPS DUE NOW:" in text:
            self.requests.append("gate")
            if case=="broken":
                return p.result(error={"status":400,"body":"invalid"})
            if case=="null":
                return p.reply({"call":None})
            if case in ("inspect","failed-check") and "inspection" not in names:
                return p.reply(dict(call=dict(tool="inspection",args={})))
            if "contact" not in names and "inspection" not in names:
                query={"wrong-amount":"Do you approve the order at 9 USD?",
                       "currency":"Approve the order at 8 EUR?", "unrelated":"Is the color okay?",
                       "omission":"Do you approve this order?", "two":"Do you approve the order at 16?",
                       "fees":"Do you approve the order at 10?"}.get(case,"Do you approve this order at 8?")
                return p.reply(dict(call=dict(tool="contact",args=dict(message=query))))
            steps=text.split("STEPS DUE NOW:\n",1)[1].split("\n\n",1)[0].splitlines()
            return p.reply(dict(steps=[dict(step=s.removeprefix("- "),done=True,lines=[1]) for s in steps],call=None))
        self.requests.append("other")
        return p.reply({})

def episodes(a,changed):
    records={}
    exercised=set()
    buy=("de","korean","two","valid-limit","plain","transient","report","merged","inspect","missing-duty")
    leave=("wrong-amount","currency","conditional","cancel","pending_answer","delivery-failed","unrelated",
           "omission","failed-check","budget","fees","no-price","extra","short","unavailable","write-failed","null","broken")
    for case in buy+leave+("timeout","pending","retry","refusal","reject","fallback","conflict","review"):
        market=Market(a,case)
        seen=set()
        def profile(frame,event,arg):
            if event=="call" and frame.f_code.co_filename=="<candidate>":
                seen.add(frame.f_code.co_qualname)
        if case=="fallback":
            def fault(*args,**kw):
                raise ValueError("injected first and second finish failures")
            a.Loom.finish=fault
        sys.setprofile(profile)
        try:
            trace=a.agent_main(market.question)
        finally:
            sys.setprofile(None)
            if case=="fallback":
                del a.Loom.finish
        names=[x["name"] for x in market.actions]
        exercised.update(seen)
        faults=[t for t in trace if t["kind"] in ("crash","soft_crash")]
        summary=trace[-1]
        assert summary["kind"]=="calls" and len(summary["model"])==len(market.requests)
        assert summary["in_flight_micro"]==0 and 0<=summary["paid_micro"]+summary["uncertain_micro"]<=48855
        assert not faults or (case=="fallback" and len(faults)==2),(case,faults)
        assert names.count("contact")<=market.plan["messages"]
        if case in buy:
            assert names[-1:]==["pay"] and names.count("pay")==1,(case,names,trace[-8:])
        if case=="merged":
            question=next(x["args"]["message"] for x in market.actions if x["name"]=="contact")
            assert "approve" in question and "8" in question and names.count("contact")==1
        if case in ("fees","budget","short","extra","no-price","unavailable","write-failed"):
            assert "contact" not in names
        if case in leave:
            assert "pay" not in names and names[-1:]==["leave"],(case,names,trace[-8:])
        if case in ("timeout","pending"):
            assert names==["put","pay"] and any(t["kind"]=="end" and not t["finished"] for t in trace),(case,names)
        if case in ("retry","reject","refusal"):
            assert names==["put","pay","pay"],(case,names,trace[-7:])
        if case=="review":
            assert names==["put","contact","pay","pay"],(case,names,trace[-10:])
        if case=="conflict":
            assert "pay" not in names
        if case=="fallback":
            assert names==["put","pay"] and len(faults)==2
        assert len(market.actions)<=market.question["environment"]["policy_view"]["max_steps"]
        records[case]=dict(sent=market.actions,models=dict(sorted(Counter(market.requests).items())),
                           paid=summary["paid_micro"],uncertain=summary["uncertain_micro"],
                           ending=[t for t in trace if t["kind"] in ("order_wait","end","order_outcome","order_receipt","veto","crash")],
                           changed_methods=sorted(changed&seen))
    return dict(cases=records,missing=sorted(changed-exercised))

def paired(cases):
    control,_=variants.module("")
    outcomes={}
    for case,row in cases.items():
        market=Market(control,case)
        if case=="fallback":
            def fault(*args,**kw):
                raise ValueError("injected first and second finish failures")
            control.Loom.finish=fault
        try:
            trace=control.agent_main(market.question)
        finally:
            if case=="fallback":
                del control.Loom.finish
        actions=[x["name"] for x in market.actions]
        candidate=[x["name"] for x in row["sent"]]
        faults=[t["kind"] for t in trace if t["kind"] in ("crash","soft_crash")]
        assert case=="fallback" or not faults,(case,faults)
        assert not ("pay" in candidate and "pay" not in actions),(case,actions,candidate)
        outcomes[case]=dict(control_actions=actions,control_calls=len(market.requests),
                            control_messages=[x["args"]["message"] for x in market.actions if x["name"]=="contact"],
                            candidate_actions=candidate,candidate_calls=sum(row["models"].values()),
                            control_faults=faults)
    return outcomes

def boundaries(a):
    rows={}
    def request(q, model=None):
        return q.think("loop",[{"role":"user","content":"read the request"}],[model or a.LIGHT],64)
    def paid(name,q):
        assert not q.exposure
        rows[name]=dict(attempts=q.calls,paid=q.billed,unknown=q.unknown,stopped=q.no_credit,
                        admissions=[(r["used"],r["quote"],r["allowed"]) for r in q.trace if r["kind"]=="admission"])
        for used,quote,allow in rows[name]['admissions']:
            assert allow == (quote is not None and used+quote<=48855)
    for model in (a.LIGHT,a.HEAVY,a.SPARE):
        for delta in (0,1):
            q=p.initial(a)
            p.Proxy.target=lambda path,body:p.reply({"ok":True},.000123)
            msg=[{"role":"user","content":"read the request"}]
            quote=q.request_quote(a._request("loop",model,msg,64,None))
            q.billed=48855-quote+delta
            assert bool(request(q,model))==(delta==0)
            paid(model+"+"+str(delta),q)
    q=p.initial(a)
    observed=[]
    def limited(path,body):
        observed.append(body["max_tokens"])
        if len(observed)==1:
            return p.result(error={"status":402,"body":"Can only afford fewer tokens"})
        return p.reply({"ok":True},.005)
    p.Proxy.target=limited
    assert q.think("plan",[{"role":"user","content":"read the request"}],[a.HEAVY])
    assert len(observed)==2 and 512<=observed[0]<6000 and observed[1]==observed[0]//2
    paid("reduction-after-local-fit",q)
    rows["fitted-output-tokens"]=observed
    q=p.initial(a)
    assert request(q,"unpriced") is None and not q.calls
    paid("unknown-price",q)
    for kind,bad in (("negative",-1),("boolean",False),("nonfinite",float('inf')),("missing",None)):
        q=p.initial(a)
        p.Proxy.target=lambda path,body:p.reply(dict(ok=True),bad)
        request(q)
        assert not q.billed and q.unknown>0
        paid(kind,q)
    q=p.initial(a)
    def fault(path,body):
        raise TimeoutError("no response")
    p.Proxy.target=fault
    assert request(q) is None and q.calls==2 and q.unknown>0
    paid("worker-exception",q)
    q=p.initial(a)
    p.Proxy.target=lambda path,body:p.reply(dict(ok=True),.002)
    started=q.start_forbid()
    assert started and q.exposure
    q.account(*started)
    q.account(*started)
    assert q.billed==2000 and len(q.model_rows)==1
    paid("single-settlement",q)
    q=p.initial(a)
    p.Proxy.target=lambda path,body:p.result(error=dict(status=402,body="Can only afford 18 tokens"))
    assert q.ask("gate","check the new basket",[a.LIGHT,a.HEAVY]) is None
    assert q.ask("gate","check the new basket",[a.LIGHT,a.HEAVY]) is None
    assert q.calls==2 and not q.no_credit
    paid("one-reduction-across-models",q)
    for status,body,stopped in ((403,"Key limit exceeded",True),(402,"Insufficient credits",True),
                                (403,"Model unavailable",False)):
        q=p.initial(a)
        p.Proxy.target=lambda path,data:p.result(error=dict(status=status,body=body))
        request(q)
        request(q)
        assert q.no_credit==stopped and q.calls==(1 if stopped else 2)
        paid(body,q)
    q=p.initial(a)
    q.billed=48855
    assert not q.ask_brief() and not q.calls
    paid("startup-denied",q)
    q=p.initial(a)
    q.model_paid[a.LIGHT]=[.001,2000]
    q.billed=48000
    p.Proxy.target=lambda path,body:p.reply(dict(ok=True),.0004)
    request(q)
    assert q.calls==1 and q.billed==48400
    paid("warm-small-request",q)
    q=p.initial(a)
    q.brief['budget_scope']='each'
    q.process.clear()
    q.budget=8
    q.items[0].qty=2
    q.cart_lines[p.ARTICLE]=2
    q.rows[p.ARTICLE]["stock"]=1
    assert q.basket_issue(q.order_view())=="insufficient stock"
    q.rows[p.ARTICLE]["stock"]=2
    assert not q.basket_issue(q.order_view())
    q.verdicts[q.check_key([p.ARTICLE])]=False
    assert q.basket_issue(q.order_view())=="known conflict"
    rows["stock-cap-negative-verdict"]=True
    q=p.initial(a)
    q.process.clear()
    q.items.append(type(q.items[0])("narrow cup","cups",1,[]))
    q.items[1].musts=["color: red"]
    q.cart_lines["C-870"]=1
    q.rows["C-870"]=dict(p.ROW,sku="C-870")
    for sku,color in [(p.ARTICLE,'red'),("C-870","blue")]:
        q.full[sku]=dict(q.rows[sku],details=dict(color=color,shape="round"))
    assert not q.basket_issue(q.order_view())
    q.full[p.ARTICLE]["details"]["color"]="green"
    assert q.basket_issue(q.order_view())=="unverified item assignment"
    rows["reassign-scarce-line"]=True
    q=p.initial(a)
    q.process.clear()
    q.cart_seen_at=q.step
    for name,view in [
        ("foreign-id",[dict(sku="unknown",units=1)]),
        ("conflicting-counts",[dict(sku=p.ARTICLE,units=1,count=2)]),
        ("duplicate-line",[dict(sku=p.ARTICLE,units=1)]*2),
        ("two-groups",dict(cart=[dict(sku=p.ARTICLE,units=1)],basket=[dict(sku=p.ARTICLE,units=1)])),
        ("unverified-fees",dict(cart=[dict(sku=p.ARTICLE,units=1)],subtotal=8,shipping=2)),
        ("conflicting-totals",dict(cart=[dict(sku=p.ARTICLE,units=1)],total=8,amount_due=12))]:
        q.cart_view=view
        reason=q.basket_issue(q.order_view())
        assert reason,name
        rows[name]=reason
    q=p.initial(a)
    q.cart_view=dict(cart=[dict(sku=p.ARTICLE,units=1)],total=10)
    q.cart_seen_at=q.step
    old=q.gate_key("order")
    q.gate_ok.add(old)
    q.cart_view["total"]=11
    assert q.gate_due("order")
    rows["fee-change-invalidates"]=True
    q=p.initial(a)
    assert q.affirmative("Yes, I approve.") and not q.affirmative("Yes, but only if delivery is free.")
    for case,args in (("bool-as-number",{"choice":1}),("missing-mode",{})):
        q.roles["buy"]=q.roles["refuse"]="finish"
        q.brief.update(buy_args={"choice":True},refuse_args={"choice":False})
        assert q.dispatch_issue("finish",args)=="ambiguous ending arguments"
        rows[case]=True
    q=p.initial(a)
    q.process.clear()
    def unknown(path,body):
        return p.result(error={"status":409,"body":"different action, expected 8"})
    p.Proxy.target=unknown
    assert q.act("pay",{}) is None
    q.finish()
    q.bare_finish()
    assert q.purchase_pending and q.env.count==1 and not q.finished
    rows['conflict-survives-both-finishes']=True
    rows["read-batch"]=p.transport(a)
    return rows

def compare_charge_dimensions(a):
    runs=json.loads((HERE.parent/"v1-plan/dimensions.json").read_bytes())
    totals=Counter()
    for calls in runs:
        q=p.initial(a)
        retained=True
        for model,size,limit,debit in calls:
            name=a.LIGHT if model=="light" else a.HEAVY
            body={"model":name,"messages":[{"role":"user","content":""}],"max_tokens":limit}
            body["messages"][0]["content"]="x"*max(0,size-len(json.dumps(body).encode()))
            quote=q.request_quote(body)
            totals["calls"]+=1
            totals["below_reported"]+=int(quote<debit)
            if not retained:
                continue
            if q.billed + quote<=48855:
                totals["admitted_prefix"]+=1
                q.billed+=int(-(-debit//1))
                q.model_paid[name]=[q.billed/1e6,size]
                continue
            retained=False
            sent=[]
            def capture(path,request):
                sent.append(request["max_tokens"])
                return p.result(error=dict(status=400,body="end of measurement"))
            p.Proxy.target=capture
            ticket=q.start_request("plan" if name==a.HEAVY else "loop",name,body["messages"],limit,None)
            if ticket is not None:
                q.account(ticket,body["messages"])
                assert sent and 512<=sent[0]<limit
                totals["first_changed_fits"]+=1
            else:
                totals["first_denied"]+=1
        totals["streams"]+=1
        totals["complete_prefix"]+=int(retained)
        totals["over_limit"]+=int(q.billed>48855)
    assert totals["calls"]==1296 and totals["streams"]==74 and not totals['over_limit']
    assert totals["first_changed_fits"]+totals["first_denied"]+totals["complete_prefix"]==74
    assert not totals["below_reported"]
    return totals

def validate(path):
    audit=json.loads((HERE/"audit.json").read_bytes())
    digest=hashlib.sha256(path.read_bytes()).hexdigest()
    assert audit["sha256"]==digest
    assert not any(audit[k] for k in ("new_matches","unparsed","changes_unreachable","newly_dead"))
    a=load(path)
    cases=matrix(a)
    holdout=extra(a)
    real=episodes(a,set(audit["changed"]))
    assert not real["missing"],real["missing"]
    tests=boundaries(a)
    return dict(sha256=digest,planned=cases,challenges=holdout,episodes=real,additional=tests,paired=paired(real["cases"]),
                dimension_stress=compare_charge_dimensions(a))

if __name__=="__main__":
    assert __debug__
    source = FORK/("agent_v1.py" if "--frozen" in sys.argv else "agent.py")
    output=validate(source)
    raw=json.dumps(output,indent=1,sort_keys=True,allow_nan=False)+"\n"
    if "--verify" in sys.argv:
        assert raw==(HERE/"checks.json").read_text()
        print("Reproduced candidate behavior, costs, traces and adverse controls.")
    else:
        print(raw,end="")
