"""Compare fee, scope and model turns through the complete shop on selected public histories."""
from pathlib import Path
import runpy,sys,json
from functools import lru_cache
if hasattr(runpy,"_get_code_from_file"):
    runpy._get_code_from_file=lru_cache(None)(runpy._get_code_from_file)
HERE=Path(__file__).resolve().parent
R=runpy.run_path(str(HERE/"replies-Codex.py"))
E=R["E"]
X=E["X"]
S=E["E"]
NAMES={"read_budget","read_request","note_reply","offer_choices","decline_hold","fill_at_decline",
       "refuse_holds","purchase_hold","order_proven","act","answer_turn","finish","turns","run"}
def trace(agent,query,answer,fee,expected):
    play=S["run"]
    play.__globals__.update(TARGET=E["TARGET"],ALT=E["ALT"],PRICE=E["PRICES"],FEE=fee,LIMIT=2400)
    main=agent[0].agent_main
    def bounded(inp):
        inp["environment"]["policy_view"]["max_steps"]=11
        return main(inp)
    agent[0].agent_main=bounded
    want="buy" if (expected["public"]["payments"] and not expected["errors"]) else "prepare"
    case=dict(query="Order one teapot. "+query,answer=answer,color="forest green",want=want)
    path=agent[0].__file__
    log=[]
    def events(frame,event,result):
        code=frame.f_code
        if code.co_filename!=path or code.co_name not in NAMES or event not in ("call","return"):return
        local=frame.f_locals
        obj=local.get("self")
        if obj is None:return
        log.append(dict(function=code.co_name,event=event,line=frame.f_lineno,
            state={k:getattr(obj,k,None) for k in ("mandate","pay_term","price_hold","term_turn","msg_used","checkout_blocked","held_call")},
            action=local.get("name") if code.co_name=="act" else None,
            result=result if code.co_name=="purchase_hold" and event=="return" else None,
            model_calls=len(obj.model_rows)))
    old=sys.getprofile()
    try:
        sys.setprofile(events)
        p=play(agent,"route",case,False)["public"]
    finally:sys.setprofile(old)
    assert log
    p.pop("errors")
    p.update(models=len(p["model"]),cost=round(len(p["model"])*.00038,7))
    assert p==expected["public"]
    return dict(events=log,public=p)

def main(wide,mid,final):
    agents={}
    rows={}
    for folder,key in ((wide,"ns"),(mid,"bs"),(final,X["read"](final/"sources.json")["selected"])):
        m=X["read"](folder/"sources.json")
        assert m["selected"]==key
        shots=[("entry","11/prepare",E["CASES"]["prepare"][0],"I prefer forest green.",47)]
        if key!="ns":
            for k,(msg,_) in R["ANSWERS"].items():
                for c in ((0,2,3) if key in ("dh","gp") else (0,)):
                    limit=(R["LIMIT"],R["EQUAL"])[c%2]
                    if c>=2:limit=limit.replace("Do not pay","Do not check out")
                    query=" ".join([R["SIGN"],R["NEUTRAL"],limit])
                    shots.append(("replies","11/"+k+"/0-0-"+str(c),query,msg,110))
        for report,i,q,answer,fee in shots:
            data=X["read"](folder/(report+".json"))
            for k in ("u49",key):
                file=folder/"arms"/(k+".py")
                assert X["H"](file)==m["trials"][k]["sha256"]
                case=k+"/"+i
                if case not in rows:
                    if k not in agents:agents[k]=S["F"]["load"](str(file))
                    rows[case]=trace(agents[k],q,answer,fee,data["rows"][k][i])
                assert rows[case]["public"]==data["rows"][k][i]["public"]
    return rows

if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(*map(Path,sys.argv[1:])),sort_keys=True))
