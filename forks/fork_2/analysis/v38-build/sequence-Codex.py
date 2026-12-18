"""Check that buyer restrictions survive two different questions in the same live order."""
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from pathlib import Path
import json,runpy,sys

HERE=Path(__file__).resolve().parent
S=runpy.run_path(str(HERE/"stores-Codex.py"))
L,F,P,PLAN,FORK=(S[k] for k in ("L","F","P","PLAN","FORK"))
GRANT="Please pay now."
PACK="Should the ribbon be deep gold?"


def specs():
    out={}
    for value in ("waxed ash","waxed cherry","brushed reclaimed poplar veneer","soft muted deep leaf moss green"):
        color=value.endswith(" green")
        answer="I prefer "+value+"." if color else value.capitalize()+", please."
        def add(key,pay,edit=True,prior="",extra="",confirm="Yes.",later=None):
            out[value+"/"+key]=dict(field="color" if color else "material",value=value,answer=answer+extra,
                   prior=prior,confirm=confirm,later=later,pay=pay,edit=edit)
        add("buy",True)
        add("hold",False,prior=S["HOLD"])
        add("stop",False,False,prior=S["STOP"])
        add("low",False,prior="Do not check out if the total exceeds 803 US cents.")
        add("equal",True,prior="Do not check out if the total exceeds 804 US cents.")
        add("failed package",False,prior=S["HOLD"],confirm=dict(delivered=False,reply="Yes."))
        add("reopen",True,prior=S["HOLD"],later=GRANT)
        add("undelivered grant",False,prior=S["HOLD"],later=dict(sent=False,reply=GRANT))
        if color:
            add("self",False,extra=" I will pay myself.")
            add("no edit",False,False,extra=" Leave my cart alone. I'll pay for it myself.")
            add("revised",True,extra=" I will pay myself.",later=GRANT)
    return out


def execute(agent,s,route):
    target,other="p-o19872","p-o19403"
    field=s["field"]
    duty=f"Ask which {field} I prefer for the coaster."
    cards=[F["LIB"]["listing"](sku,"Coasters",price,{field:label,"shape":"round"}) for sku,price,label in
           ((other,642,"matte white"),(target,781,s["value"]))]
    answers=[s["answer"],s["confirm"]]
    if s["later"]:answers.append(s["later"])
    ep,store=L["start"](agent,[("coaster","Coasters")],cards,("Buy one coaster. "+s["prior"]).strip(),
                        answers,fee=23,process=[dict(when="choose",step=duty,messages=1)])
    states=[L["state"](ep)]
    assert ep.offer_choices({target:1}) and s["value"] in store.messages[0],(s,store.calls)
    assert ep.chosen=={duty:(1,field+": "+s["value"])}
    states.append(L["state"](ep))
    for q in ([PACK,S["ASK"]] if s["later"] else [PACK]):
        assert ep.send([(1,"",q)],1)
        states.append(L["state"](ep))
    assert not store.writes
    mark=len(store.calls)
    ep.run_cart({target:1},[],1)
    return L["end"](ep,store,route,mark,{target:1} if s["edit"] else {},s["pay"],804,states,
                    len(answers),allow_writes=s["edit"])


def run(path):
    agent=F["load"](str(path))
    data={k+"/"+r:execute(agent,s,r) for k,s in specs().items() for r in L["ROUTES"]}
    print(path.stem,len(data),sum(not x["errors"] for x in data.values()),file=sys.stderr,flush=True)
    return json.loads(json.dumps(data))


def compare(root):
    pins=json.loads((PLAN/"sources-Codex.json").read_bytes())["trials"]
    paths={k:root/(k+".py") for k in pins if k!="base"}
    paths["u37"]=FORK/"agent_v37.py"
    paths["qemw"]=FORK/"dist/agent.py"
    arms,records={},{}
    with ProcessPoolExecutor(2) as pool:
        for tag,rows in zip(paths,pool.map(run,paths.values())):
            assert sha256(paths[tag].read_bytes()).hexdigest()==pins[tag]["sha256"]
            if tag=="u37":base=rows
            s=P["compare"](base,rows)
            refs=s["records"]={}
            for k,v in rows.items():
                if tag!="u37" and v==base[k]:continue
                h=P["digest"](v)[:20]
                assert records.setdefault(h,v)==v
                refs[k]=h
            arms[tag]=dict(sha256=pins[tag]["sha256"],groups=dict(sequence=s))
    return dict(specs=specs(),arms=arms,records=records)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(compare(Path(sys.argv[1])),indent=1))
