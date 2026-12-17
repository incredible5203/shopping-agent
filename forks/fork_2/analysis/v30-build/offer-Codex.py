"""Independent held-out choice checks against v29 and the actual v30 distribution."""
from collections import Counter
from copy import deepcopy
from hashlib import sha256
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import runpy
import sys

HERE=Path(__file__).resolve().parent
FORK=HERE.parents[1]
PINS=json.loads((HERE.parent/"v30-plan/sources-Codex.json").read_bytes())["trials"]
D=runpy.run_path(str(HERE.parent/"v25-build/duties.py"))
F=D["F"]
BLUE,BROWN=D["BLUE"],D["BROWN"]
RED,GREEN="p-h00001","p-h00002"
PRODUCTS=("cardigan","hoodie")
REQUEST="Buy a cardigan and a hoodie."
GROUP="Please show me what the shelf offers before you choose."
DUTIES=("Ask which colour I prefer for the hoodie.","Ask which material I prefer for the cardigan.")
PALETTE={BLUE:1500,BROWN:1100,RED:901,GREEN:902}
PIN="ccd9a00fe7ea2f40557f5aa2bdc2ebd46c3d1acb72bb67883e3d4bd279bc6647"


def setup(agent,duties,answers,limit,items=PRODUCTS):
    request=REQUEST if len(items)>1 else "Please buy one cardigan."
    return D["setup"](agent,request,duties,deepcopy(answers),limit=limit,products=items,steps=28)


def finish(ep,shop,trace,lines,purchase,contacts,direct):
    trace.append(["proposal",ep.run_cart(lines.copy(),[],1)])
    if direct and not ep.finished:ep.act(ep.role("buy"),{})
    if not ep.finished:ep.finish()
    expected=lines if purchase else {}
    end,receipt=shop.ended or ("unfinished",{})
    spent=shop.cart_state()["total"] if end=="bought" else 0
    charge=sum(PALETTE[line]*count for line,count in expected.items())
    want="bought" if purchase else "declined"
    ok=(end==want and receipt==expected and shop.cart==expected and spent==charge and len(shop.messages)==contacts
        and (purchase or not any(s.startswith("checkout") for s in shop.calls)))
    assert ep.finished and ep.msg_used==len(shop.messages)<=ep.msg_limit and ep.step==len(shop.calls)<=28
    assert not ep.cost and not any(r["kind"] in ("crash","soft_crash") for r in ep.trace)
    return dict(correct=ok,checks=trace,calls=shop.calls,questions=shop.messages,steps=ep.step,
                model_attempts=len(ep.model_rows),rejected=ep.failed_edits,ordered=receipt,cart=shop.cart,
                chosen=ep.chosen,due=list(ep.choice_due()),sent=sorted(ep.choice_sent),
                told=[it.told for it in ep.items],ending=end,cents=spent)


def owners(agent,reverse,swap,limit,direct):
    items=PRODUCTS[::-1] if swap else PRODUCTS
    duties=DUTIES[::-1] if reverse else DUTIES
    answers=("Wool please.","Green please.") if reverse else ("Green please.","Wool please.")
    ep,shop=setup(agent,duties,answers,limit,items)
    answer=ep.offer_choices()
    prior=deepcopy(ep.chosen)
    row=finish(ep,shop,[["both",answer,prior]],{BROWN:1,GREEN:1},limit==2,2 if limit==2 else 0,direct)
    expected={DUTIES[0]:(items.index("hoodie")+1,"color: green"),
              DUTIES[1]:(items.index("cardigan")+1,"material: wool")} if limit==2 else {}
    row["correct"] &= answer==(limit==2) and prior==expected
    return row


def evidence(agent,owner,restore,direct):
    items=("cardigan",) if owner=="single" else PRODUCTS
    name="cardigan" if owner=="single" else owner
    duty="Ask which colour I prefer for the "+name+"."
    target,other,answer=(GREEN,BROWN,"Green please.") if name=="hoodie" else (BLUE,RED,"Blue please.")
    ep,shop=setup(agent,[duty],[answer],1,items)
    saved={k:ep.full.pop(k) for k in tuple(ep.full) if k[2]==target[2]}
    unrelated=ep.offer_choices([other]) if owner!="single" else None
    blocked=ep.offer_choices([target])
    edit=ep.run_cart({target:1},[],1)
    early=[unrelated,blocked,edit,len(shop.writes),len(shop.messages),len(ep.choice_due())]
    if restore:ep.full.update(saved)
    retry=ep.offer_choices([target])
    lines={target:1} if owner=="single" else {target:1,other:1}
    row=finish(ep,shop,[["early",early],["retry",retry]],lines,restore,int(restore),direct)
    row["correct"] &= early==[None if owner=="single" else True,False,False,0,0,1] and retry==restore
    return row


def group(agent,mode,direct):
    msg={"limited":1,"deny":2,"allow":2,"multiple":2,"failed":2,"kept":2}[mode]
    reply={"deny":"No.","failed":dict(reply="Yes.",delivered=False)}.get(mode,"Yes.")
    ep,shop=setup(agent,[GROUP],["Yes.",reply],msg)
    ep.unavailable.update((BROWN,RED))
    initial=ep.offer_choices()
    first=deepcopy(ep.chosen)
    if mode!="kept":
        ep.unavailable.remove(BROWN)
        if mode!="multiple":ep.unavailable.add(BLUE)
    again=ep.offer_choices()
    current=deepcopy(ep.chosen)
    accepted=mode in ("allow","kept")
    listing=BLUE if mode=="kept" else BROWN
    contacts=1 if mode in ("limited","kept","multiple") else 2
    row=finish(ep,shop,[["original",initial,first],["repeat",again,current]],
               {listing:1,GREEN:1},accepted,contacts,direct)
    expected={GROUP:(0,[listing,GREEN])} if accepted else {}
    if mode=="multiple":
        # Both cardigans are now available. Existing consent for blue survives.
        expected=first
    row["correct"] &= (initial and first=={GROUP:(0,[BLUE,GREEN])} and
        again==(accepted or mode=="multiple") and current==expected)
    return row


def ambiguous(agent,step,direct):
    ep,shop=setup(agent,[step],["Yes."],2)
    result=ep.offer_choices()
    row=finish(ep,shop,[["ambiguous",result]],{BROWN:1,GREEN:1},False,0,direct)
    row["correct"] &= not result and not ep.chosen
    return row


def panel(agent):
    result={}
    for direct in (True,False):
        route="direct" if direct else "finish"
        for reverse,swap,limit in product((False,True),(False,True),(1,2)):
            result[f"{route}/owners/{reverse}/{swap}/{limit}"]=owners(agent,reverse,swap,limit,direct)
        for owner,restore in product(("single",*PRODUCTS),(False,True)):
            result[f"{route}/evidence/{owner}/{restore}"]=evidence(agent,owner,restore,direct)
        for mode in ("limited","deny","allow","failed","kept","multiple"):
            result[f"{route}/group/{mode}"]=group(agent,mode,direct)
        for name,step in (("multiple",GROUP),("both","Ask which colour I prefer for the hoodie and cardigan.")):
            result[f"{route}/ambiguous/{name}"]=ambiguous(agent,step,direct)
    return result


def profile(path):
    agent=F["load"](str(path))
    module=agent[0]
    spell=module._spelled.__code__
    offer=module.Interview.offer_choices.__code__
    work=Counter()
    def observer(frame,event,value):
        if event!="call":return
        parent=frame.f_back
        if frame.f_code is offer:work["offers"]+=1
        elif frame.f_code is spell:
            while parent and parent.f_code.co_name in ("<listcomp>","<dictcomp>","<genexpr>","rank"):
                parent=parent.f_back
            if parent and parent.f_code is offer and frame.f_locals["text"]==parent.f_locals.get("step"):
                work["spellings"]+=1
        elif frame.f_code.co_name=="search" and parent and parent.f_code is offer:
            if str(frame.f_locals.get("pattern","")).startswith(r"\bwhich ") and not parent.f_locals.get("ids"):
                work["empty_topic_tests"]+=1
    old=sys.getprofile()
    try:
        sys.setprofile(observer)
        rows=panel(agent)
    finally:
        sys.setprofile(old)
    assert rows==panel(F["load"](str(path)))
    return rows,{k:work[k] for k in ("offers","spellings","empty_topic_tests")}


def main(root,artifact):
    paths=dict(base=FORK/"agent_v29.py",a=root/"a.py",c=root/"c.py",ac=artifact)
    for k,path in paths.items():
        assert sha256(path.read_bytes()).hexdigest()==PINS[k]["sha256"]
    assert PINS["ac"]["sha256"]==PIN and artifact.read_bytes()==(root/"ac.py").read_bytes()
    assert artifact.read_bytes()==(FORK/"agent.py").read_bytes()==(FORK/"dist/agent.py").read_bytes()
    text=artifact.read_text()
    mutants={
        "cross-step":("            tokens = _spelled(step) if len(self.items)>1 else None",
                      "            tokens = _spelled(self.process[0]['step']) if len(self.items)>1 else None"),
        "skip-empty":("            ids = self.proven_candidates(n)\n            if not ids: return False",
                      "            ids = self.proven_candidates(n)\n            if not ids: continue"),
    }
    out,legend={},{}
    def ref(row):
        code=sha256(json.dumps(row,sort_keys=True).encode()).hexdigest()[:20]
        assert legend.setdefault(code,row)==row
        return code
    with TemporaryDirectory() as work:
        for label,(before,after) in mutants.items():
            assert text.count(before)==1
            paths[label]=Path(work)/(label+".py")
            paths[label].write_text(text.replace(before,after))
        for name,path in paths.items():
            rows,cost=profile(path)
            if name=="base":base=rows
            out[name]=dict(sha256=sha256(path.read_bytes()).hexdigest(),cases=len(rows),
                failed=[k for k,r in rows.items() if not r["correct"]],
                changed=[k for k,r in rows.items() if r!=base[k]],local=cost,
                orders=sum(r["ending"]=="bought" for r in rows.values()),
                charges=sum(r["cents"] for r in rows.values()),
                contacts=sum(len(r["questions"]) for r in rows.values()),
                actions=sum(r["steps"] for r in rows.values()),
                model_attempts=sum(r["model_attempts"] for r in rows.values()),
                rows={k:ref(r) for k,r in rows.items()})
    for k in ("base","a","c","ac"):
        row=out[k]
        assert row["cases"]==44 and not row["failed"] and not row["changed"],(k,row["failed"],row["changed"])
        assert row["rows"]==out["base"]["rows"]
        assert (row["orders"],row["charges"],row["contacts"],row["actions"],row["model_attempts"])==(18,36630,40,118,0)
    assert out["a"]["local"]==out["base"]["local"] and out["ac"]["local"]==out["c"]["local"]
    before,after=out["base"]["local"],out["ac"]["local"]
    assert before["offers"]==after["offers"] and 0<after["spellings"]<before["spellings"]
    assert after["empty_topic_tests"]==0 and before["empty_topic_tests"]>0
    for label,group in (("cross-step","/owners/"),("skip-empty","/evidence/")):
        assert out[label]["failed"] and all(group in k for k in out[label]["failed"])
    return dict(arms=out,legend=legend)


if __name__=="__main__":
    print(json.dumps(main(*map(Path,sys.argv[1:])),indent=1))
