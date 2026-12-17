"""Trace purchase decisions and intervene at one point at a time in disposable agents."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import runpy, json, sys

HERE = Path(__file__).resolve().parent
PREV = HERE.parent/"v28-followup"
J = runpy.run_path(str(PREV/"integration-Codex.py"))
R, I, F, D = (J[k] for k in ("R","I","F","D"))
revision = R["R"]
digest = J["S"]["digest"]
prior = J["read"]("integration")["arms"]
specs = dict(independent=I["cases"](), revision=revision["cases"]())


def load(path, mode):
    """Observe the invoked checks. Never run a check again to infer its result."""
    agent = F["load"](str(path))
    cls = agent[0].Loom
    events = []
    read = cls.read_process
    def read_process(self, brief):
        if mode=="approval" and not brief.get("process"):
            brief = dict(brief, process=[dict(step=D["APPROVE"],when="order",messages=1)])
        read(self,brief)
    cls.read_process = read_process
    def wrap(name):
        original = getattr(cls,name)
        def runner(self,*args,**kwargs):
            if name=="note_reply":
                events.append(["question",args[-1],self.mandate])
            if name=="purchase_hold":
                events.append(["try",self.mandate,self.budget,[e["cap"] for e in self.spending_limits.values()],
                               len(self.process),bool(self.cancelled_order),len(self.refused_baskets)])
            result=original(self,*args,**kwargs)
            if name=="request_scope":
                events.append(["request",result])
            if name=="note_reply":
                permission=getattr(self,"checkout_permission",None)
                events.append(["answer",self.shopper_words[-1],self.reply_failed,self.mandate,
                               permission[1] if permission else None])
            if name=="order_question" and events and events[-1][0]=="question":
                events.append(["payment_question",bool(result)])
            if name=="spending_hold" and kwargs.get("payable"):
                events.append(["spending",result])
            if name in ("approval_hold","reply_holds","purchase_duty_hold","purchase_hold"):
                if name=="purchase_hold" and not result and mode=="withhold":
                    result="Payment withheld"
                events.append([name,result])
            return result
        setattr(cls,name,runner)
    for name in ("request_scope","note_reply","order_question","approval_hold","reply_holds",
                 "spending_hold","purchase_duty_hold","purchase_hold"):
        wrap(name)
    env=agent[0]._EnvLane
    original_call=env.call
    def call(self,name,*args,**kwargs):
        if name==J["L"]["ROLES"]["buy"]:
            assert events[-1]==["purchase_hold",""] and not self.ahead and not self.kept,events
            events.append(["checkout",self.step+1])
        return original_call(self,name,*args,**kwargs)
    env.call=call
    return agent,events


def run(bundle,suite,case,multi,route):
    agent,events=bundle
    events.clear()
    if suite=="independent":
        row=I["exercise"](agent,case,multi,route)
    else:
        row=revision["exercise"](D,agent,case,multi,route)
    row=R["normalize"](row,suite=="independent")
    assert row["buy"]==sum(e[0]=="checkout" for e in events)
    assert not row["cost"] and row["steps"]<=24 and row["state"] in ("bought","declined")
    return row,list(events)


def summarize(rows,base):
    return J["summary"](rows,base)["counts"]


def main(work):
    index={}
    def ref(obj):
        return index.setdefault(json.dumps(obj,sort_keys=True),len(index))
    result={}
    for name in ("base","scr"):
        path=work/(name+".py")
        assert sha256(path.read_bytes()).hexdigest()==prior[name]["sha256"]
        control=load(path,"control")
        duty=load(path,"approval")
        late=load(path,"withhold")
        groups={}
        for suite,tests in specs.items():
            baseline,changed,blocked={},{},{}
            flows={}
            for key,case in tests.items():
                for multi in (False,True):
                    for route in ("direct","finish"):
                        tag=f"{key}/{int(multi)}/{route}"
                        args=(suite,case,multi,route)
                        base,trace=run(control,*args)
                        modified,history=run(duty,*args)
                        baseline[tag],changed[tag]=base,modified
                        # Preserve every incorrect charge and one positive route for every other script.
                        if (not base["correct"] and base["buy"]) or (not multi and route=="direct"):
                            stop,forced=run(late,*args)
                            assert not stop["buy"]
                            blocked[tag]=stop
                            flows[tag]=dict(control=ref([trace,base]),approval=ref([history,modified]),
                                            withhold=ref([forced,stop]))
            prior_group=prior[name]["groups"][suite]
            assert digest(baseline)==prior_group["digest"], (name,suite)
            errors=[k for k,v in baseline.items() if not v["correct"] and v["buy"]]
            assert len(errors)==prior_group["counts"]["unauthorized"]
            subset=lambda rows:{k:rows[k] for k in errors}
            counts=Counter()
            for k in errors:
                events=json.loads(next(s for s,i in index.items() if i==flows[k]["control"]))[0]
                key=k.split("/")[0]
                before=next(e[1] for e in events if e[0]=="request")
                last=next(e for e in events if e[0]=="try")
                assert not last[1] and last[4:]==[0,False,0]
                assert ["spending",""] in events and ["purchase_duty_hold",""] in events
                assert ["purchase_hold",""] in events
                assert baseline[k]["messages"]==changed[k]["messages"]
                counts.update(initially_unrestricted=not before,cleared=bool(before),
                              reply_check_used=any(e[0]=="reply_holds" for e in events),
                              originally_cancelled=before=="stop",paid_cents=baseline[k]["charge"],
                              original_cancel_edits=baseline[k]["edits"] if before=="stop" else 0,
                              still_paid_with_duty=changed[k]["buy"],late_edits=blocked[k]["edits"],
                              edits=baseline[k]["edits"],late_ending=blocked[k]["state"]=="declined")
            groups[suite]=dict(verified_control_digest=digest(baseline),control=summarize(baseline,baseline),
                approval=summarize(changed,baseline),unauthorized=errors,observations=counts,
                late_on_unauthorized=summarize(subset(blocked),subset(baseline)),flows=flows)
        result[name]=groups
    return dict(arms=result,legend=[json.loads(s) for s in index],
                event_schema=dict(answer=["text","failed","mandate","affirmative_or_null"],
                    attempt=["mandate","budget","ledger_caps","process_count","cancelled","refused_baskets"]),
                intervention=D["APPROVE"],method="Trace indices refer to [events, normalized store actions]. All calls are local.")


if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1])),indent=2))
