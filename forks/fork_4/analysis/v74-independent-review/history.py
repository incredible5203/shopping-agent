"""Replay the v74 first writes and audit the historical records by task."""
from pathlib import Path
from collections import Counter
import json
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import review as v

def historical():
    assert v.digest(v.committed(v.V74,"agent_v74.py")) == v.PINS["v74"]
    def read(revision,file):
        return json.loads(v.committed(revision,"analysis/"+file+".json"))
    release = read(v.V74,"v74-build/out/integrated-source")
    assert release == read(v.V74,"v74-build/out/integrated-distribution")
    assert release["pin"]==v.PINS["v74"]
    rows = release["rows"]
    individual = {k.split("/")[0]:z for k,z in rows.items() if k.endswith("/single")}
    assert len(individual)==540 and len(rows)==703
    assert all(r["candidate"]==r["reference"] for r in rows.values())
    assert all(r["verdict"]==individual[k.split("/")[0]]["verdict"] for k,r in rows.items())
    matched = read(v.PLAN,"v75-plan/out/causes75")
    assert matched["pins"][0]["sha256"]==v.PINS["v74"]
    for k,r in matched["rows"].items():
        assert r["outcome"]==individual[k]["candidate"] and r["verdict"]==individual[k]["verdict"]
    stops = {k:r for k,r in matched["rows"].items() if r["verdict"]=="false_decline"}
    assert set(stops)=={k for k,r in individual.items() if r["verdict"]=="false_decline"}
    splits = {f"{i}/{approval}":Counter(r["verdict"] for r in individual.values()
              if (r["lines"],r["approval"])==(i,approval)) for i in (1,2,3) for approval in (False,True)}
    totals = Counter(r["verdict"] for r in individual.values())
    assert totals == {"false_decline":115,"correct_order":331,"correct_decline":88,"unfinished":6}
    return dict(individual=totals,by_lines_approval=splits,
                worlds=len({r["world"] for r in individual.values()}),
                grouped=len(rows)-len(individual),first_return=Counter(r["first"] for r in stops.values())),stops

def first_writes():
    # Use the pinned supplier and prefix driver, excluding its variant builder.
    recipe = v.committed(v.V74,"analysis/v72-build/rank.md")
    assert v.digest(recipe)=="abb268efcfc6eed5140721cf9910a984d20b6bb93f5afaffacc2d24269b635ed"
    code = recipe.decode().split("<<'PY'\n",1)[1].split("def fixture(",1)[0]
    code = code.replace("'working':'agent.py','dist':'dist/agent.py'",
                        "'working':'agent_v72.py','dist':'agent_v72.py'")
    ns = {}
    exec(compile(code,"<pinned prefix driver>","exec"),ns)
    blob = v.committed(v.V74,"agent_v74.py")
    assert v.digest(blob)==v.PINS["v74"]
    agent = ns["module"](blob,"agent_v74.py")
    baseline = json.loads(v.committed(v.PLAN,"analysis/v75-plan/out/front75.json"))
    assert baseline["control"] == v.digest(v.committed(v.V74,"agent_v72.py"))
    first = []
    for key,case in sorted(ns["cases"].items()):
        plan = ns["trials"][key]["actions"]
        for pos,action in enumerate(plan):
            if action["name"]=="put_quantity" and action["args"].get("verb_type")=="plus":
                row=ns["proposed"](agent,case,plan[:pos+1])
                assert not row["crashes"]
                first.append([key,row])
                break
    assert len(first)==417
    witness = v.digest(json.dumps(first,sort_keys=True).encode())
    assert witness==baseline["baseline"],witness
    history,stops=historical()
    details={}
    for key,event in sorted(ns["wrong"].items()):
        assert event==stops[key]["bad"][0]
        # Independently replay the proposal without calling the diagnostic pickers first.
        rerun=ns["pilot"](agent,key)
        assert not rerun["crashes"]
        generated=[]
        def observe(frame,kind,value):
            if (kind=="return" and frame.f_code==agent.Heron.cart_calls.__code__
                    and frame.f_back.f_code.co_name=="snapshot"):
                obj=frame.f_locals["self"]
                generated.append(dict(arguments=value,
                    verb=obj.schemas[obj.cart_tool]["properties"]["verb_type"]["enum"]))
        previous=sys.getprofile()
        sys.setprofile(observe)
        try:
            detail=ns["inspect_first"](agent,key)
        finally:
            sys.setprofile(previous)
        assert len(generated)==1 and set(generated[0]["verb"])=={"plus","discard"}
        proposed=ns["trials"][key]["actions"][event["step"]-1]
        case=ns["cases"][key]
        line=case["lines"][event["line"]-1]
        identifier=detail["id"]
        product=next(r for r in case["products"] if r["id"]==identifier)
        assert not ns["shop"].matches(product,line)
        assert detail["actual"]["conflict"]==rerun["conflict"]
        assert bool(detail["added"])==bool(rerun["added"])
        assert detail["wire"]==rerun["calls"]
        alternatives=[r for r in case["products"] if r["id"] in detail["alt"]]
        assert alternatives and all(ns["shop"].matches(r,line) for r in alternatives)
        def relevant(r):
            field=line["criterion"]["field"]
            return dict(id=r["id"],price=r["price"],stock_ok=r["stock_ok"],
                        field=field,value=r.get("brand") if field=="brand" else r["facts"].get(field))
        details[key]=dict(event=event,requested=line,example=relevant(product),alternative=relevant(alternatives[0]),
                          inspection=detail,recorded=proposed,generated=generated[0],without_pickers=rerun,first_return=stops[key]["first"])
    assert len(details)==88
    summary=dict(physical_baseline="v74",historical_reference="v72",first_write_digest=witness,
                 tested=len(first),sent=sum(int(r["match"]) for _,r in first),bad_prefixes=len(details),
                 conflict=sum(bool(r["without_pickers"]["conflict"]) for r in details.values()),
                 added=sum(r["without_pickers"]["added"] for r in details.values()),
                 cheaper=sum(r["event"]["cheaper"] for r in details.values()),
                 alternatives=sum(r["event"]["target"]==r["event"]["best"]=="before" for r in details.values()),
                 field=Counter(r["event"]["problem"] for r in details.values()),
                 invalid_edit=sum(bool(r["inspection"]["shape"]) for r in details.values()),
                 picked=sum(bool(r["inspection"]["candidate"]) for r in details.values()),
                 diagnostic_only=sum(bool(r["inspection"]["candidate"]) and bool(r["inspection"]["shape"]) for r in details.values()))
    assert all(set(r["inspection"]["shape"])<={"args.verb_type is required"} for r in details.values())
    return dict(history=history,replay=summary,examples=details)

if __name__=="__main__":
    assert __debug__ and sys.flags.isolated and sys.dont_write_bytecode
    result=first_writes()
    print(result["history"],result["replay"])
    file=v.HERE/"history.json"
    raw=json.dumps(result,sort_keys=True,indent=1)+"\n"
    if sys.argv[1:]==["--record"]:file.write_text(raw)
    assert raw==file.read_text()
