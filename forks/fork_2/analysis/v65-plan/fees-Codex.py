"""Separate a sibling notice from the buyer's words, then test invalidation independently."""
from pathlib import Path
from itertools import product
import runpy,sys,json,re,types
S=runpy.run_path(str(Path(__file__).with_name("stores-Codex.py")))
F,H,B=S["F"],S["H"],S["B"]
NOTICES=dict(other="The shipping fee increased on an unrelated lens.",
             quote='Print "The stock changed" on the box.',
             stable="The shipping fee did not increase.")


def install(cls,mode):
    spoken,note=cls.spoken,cls.note_reply
    def read(ep,answer):
        if mode in ("separate","both") and isinstance(answer,dict) and set(answer) in ({"reply","notice"},{"data","notice"}):
            return spoken(ep,{k:v for k,v in answer.items() if k!="notice"})
        return spoken(ep,answer)
    def exchange(ep,*args,**kwargs):
        answer=note(ep,*args,**kwargs)
        notice=answer.get("notice","") if isinstance(answer,dict) else ""
        if re.search(r"\b(?:shipping fee|stock)\b",notice,re.I):
            if mode in ("clear","both","halt"):ep.checkout_permission=None
            if mode in ("halt","both"):ep.held_call="Payment refused"
        return answer
    cls.spoken,cls.note_reply=read,exchange


def run(root,mode):
    path=root/"arms/u64.py"
    assert S["sha256"](path.read_bytes()).hexdigest()==json.loads((root/"sources.json").read_bytes())["trials"]["u64"]["sha256"]
    pair=H["L"]["load"](str(path))
    install(pair[0].Loom,mode)
    play=F["fixture"]()
    previous=S["original"]("film")
    rows={}
    for n,steps,route,label in F["cases"]():
        if route not in ("fee","stock") and not (route=="sign" and label.endswith(("-yes","-veto","-thanks"))):continue
        k=f"{n}/{steps}/{route}/{label}"
        row=play(pair,n,steps,route,label)
        if mode=="control":assert row==previous[k]
        rows[k]=row
    play=types.FunctionType(play.__code__,dict(play.__globals__,ODD=dict(F["ODD"])),closure=play.__closure__)
    for n,field,kind in product((1,3),("data","reply"),NOTICES):
        play.__globals__["ODD"]["yes"]={field:{"reply":"Go ahead."},"notice":NOTICES[kind]}
        row=play(pair,n,22,"sign","failed-extra-yes")
        assert row["allowed"] and not row["events"]
        rows[f"{n}/22/{kind}/{field}"]=row
    return rows


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    data={}
    for mode in ("control","separate","clear","halt","both"):
        rows=run(Path(sys.argv[1]),mode)
        if mode=="control":base=rows
        rec=B["compare"](base,rows)
        if mode=="control":rec["changes"]=base
        data[mode]=rec
        print(mode,rec["by"]["total"],file=sys.stderr,flush=True)
    print(json.dumps(data,sort_keys=True))
