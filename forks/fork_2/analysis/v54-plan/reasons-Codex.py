"""Measure a distinct refusal tool and a shared discriminator. Instrumentation is never installed."""
from pathlib import Path
from itertools import product
from copy import deepcopy
import sys,runpy,json
S=runpy.run_path(str(Path(__file__).with_name("shops-Codex.py")))
OLD="Sorry, nothing in the store meets all of your requirements, so I am not buying anything."
NEUTRAL="No order placed."


def rewrite(mod,scope):
    original=mod.Loom.quiet
    def quiet(ep,name,args):
        result=original(ep,name,args)
        if scope=="global":
            for k,v in result.items():
                if v==OLD:result[k]=NEUTRAL
        elif (name==ep.role("refuse") and name!=ep.role("buy") and
              getattr(ep,"checkout_blocked",None)=="Payment withheld" and ep.opening_block(False)):
            prop=ep.schemas[name].get("properties",{}).get("reason",{})
            if (result.get("reason")==OLD and set(prop)<={"type","maxLength","description"}
                    and prop.get("type")=="string" and prop.get("maxLength",999)>=len(NEUTRAL)):
                result["reason"]=NEUTRAL
        return result
    mod.Loom.quiet=quiet
    return original


def examples(pair):
    old=runpy.run_path("forks/fork_2/analysis/v53-plan/cart-Codex.py")
    probe,_=old["S"]["setup"](pair,[],[])
    probe.request="Buy a basin. I'll pay for this myself."
    probe.checkout_blocked="Payment withheld"
    records={}
    for shared,kind in product((False,True),("text","short","enum","optional","control","pattern","minimum","kept")):
        name="end"
        probe.role=lambda tag:name if shared or tag=="refuse" else "charge"
        key="mode" if kind=="control" else "reason"
        schema=dict(type="string")
        if kind=="short":schema["maxLength"]=7
        if kind=="enum":schema["enum"]=["decline","purchase"]
        if kind=="pattern":schema["pattern"]="^Sorry"
        if kind=="minimum":schema["minLength"]=40
        probe.schemas[name]=dict(properties={key:schema},required=[] if kind=="optional" else [key])
        probe.brief.update(buy_args={key:NEUTRAL},refuse_args={} if kind=="optional" else {key:"decline"},quiet_decline=kind!="kept")
        args=probe.quiet(name,probe.brief["refuse_args"])
        records[f"{int(shared)}/{kind}"]=dict(args=args,classified=probe.ending_action(name,args))
    return records


def main(root):
    results={}
    for scope in ("original","global","local"):
        pair=S["load"](root,"pf")
        saved=pair[0].Loom.quiet
        try:
            if scope!="original":rewrite(pair[0],scope)
            cases={f"{w}/{c}/{f}/{n}":S["play"](pair,w,c,f,n)
                   for w,c,f,n in product(S["WORLDS"],S["CASES"],(0,1),(0,1))}
            schemas=examples(pair)
        finally:pair[0].Loom.quiet=saved
        if scope=="original":base=cases
        edits={}
        for k,r in cases.items():
            ref=deepcopy(base[k])
            if ref==r:continue
            assert ref["calls"][-1][1]==dict(reason=OLD)
            assert r["calls"][-1][1]==dict(reason=NEUTRAL)
            ref["calls"][-1][1]=dict(reason=NEUTRAL)
            assert ref==r
            edits[k]=NEUTRAL
        results[scope]=dict(changed=edits,schemas=schemas,ambiguous=sum(t["classified"]=="unknown" for t in schemas.values()))
        print(scope,len(edits),results[scope]["ambiguous"],file=sys.stderr,flush=True)
    return results


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
