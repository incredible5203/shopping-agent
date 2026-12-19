"""Inject a single reading error without changing the user or the proposed tool sequence."""
from pathlib import Path
from itertools import product
from collections import Counter
import runpy,sys,json
A=Path("forks/fork_2/analysis")
I=runpy.run_path(str(A/"v55-build/independent-Codex.py"))


def probe(pair,w,case,full,mode,repair=None):
    module,client=pair
    main=module.agent_main
    changed=[]
    def intercept(state):
        original=client.post_verbose
        def post(self,route,body):
            reply=original(self,route,body)
            if route!="/environment/call" and "You prepare a shopping task" in json.dumps(body):
                message=reply.data["choices"][0]["message"]
                data=json.loads(message["content"])
                if mode=="qty":data["items"][0]["quantity"]+=1
                elif mode=="noun":data["items"][0]["name"]="supply"
                elif mode=="line":data["items"].pop()
                elif mode=="spare":data["roles"]["compare"]=data["roles"]["cart"]
                elif mode=="budget":data["budget"]=80
                if repair:repair(state["environment"]["policy_view"]["query"],data["items"])
                message["content"]=json.dumps(data)
                changed.append(mode)
            return reply
        client.post_verbose=post
        try:return main(state)
        finally:client.post_verbose=original
    module.agent_main=intercept
    try:out=I["play"](pair,w,case,full,39)
    finally:module.agent_main=main
    assert changed
    return out


def main(root):
    ref=json.loads((A/"v55-build/independent-Codex.json").read_bytes())
    original=ref["control"]|ref["changes"]
    results={}
    for arm in ("u55","c"):
        pair=I["X"]["F"]["load"](str(root/"arms"/(arm+".py")))
        totals,rows={},{}
        for w,case,full,mode in product(I["WORLDS"],("normal","both","defer","label"),("empty","full"),
                                        ("original","qty","noun","line","spare","budget")):
            if mode=="line" and len(I["WORLDS"][w][1])<2:continue
            key=f"{w}/{case}/{full}"
            row=probe(pair,w,case,full,mode)
            if mode=="original":assert row==original[key+"/39"]
            rows[key+"/"+mode]=row
            count=totals.setdefault(mode,Counter())
            count.update(row["errors"])
            count.update(cases=1,correct=not row["errors"],valid=bool(row["charge"] and not row["errors"]))
        if arm=="u55":base=rows
        assert rows==base
        results[arm]=dict(totals=totals,rows=rows if arm=="u55" else {})
    return results


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
