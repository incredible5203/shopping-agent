"""Check review vetoes, actual fallback pools and unchanged inputs on previous real output."""
from pathlib import Path
from hashlib import sha256
from tempfile import TemporaryDirectory
import json,sys,runpy

HERE=Path(__file__).resolve().parent
T=runpy.run_path(str(HERE/"recovery-Codex.py"))
G=runpy.run_path(str(HERE.parent/"v30-plan/history-Codex.py"))
I,R=G["I"],G["R"]
OLD=G["read"](HERE.parent/"v30-plan/history-Codex.json")["episodes"]
WATCH={(r["cell"],r["task"]):r for r in OLD if r["event"]=="stock" or r["vetoes"]}


def measure(path,ep,disk,calls,clock):
    conflicts,decisions,pools=[],[],[]
    strict={}
    def track(frame,event,value):
        if event!="return":return
        fn=frame.f_code.co_name
        if fn not in ("review_requirement","need_holds","proven_candidates","purchase_hold","review_verdict"):return
        f=frame.f_locals
        a=f.get("self")
        if not a or frame.f_code is not getattr(getattr(type(a),fn,None),"__code__",None):return
        if fn=="need_holds" and frame.f_back.f_code.co_name=="review_requirement" and f["strict"]:
            strict[id(frame.f_back)]=value
        if fn=="review_requirement":
            result=strict.pop(id(frame),None)
            if value.get("state")=="confirmed" and value.get("source")=="listing_attributes":
                row=dict(line=f["ident"],need=f["need"],pairs=f["known"],strict=result)
                if row not in conflicts:conflicts.append(row)
        if fn=="proven_candidates" and frame.f_back.f_code.co_name=="proven_basket":
            pools.append(dict(step=a.step,left=a.max_steps-a.step,owner=f["number"],ids=value,
                held=sorted(i for i,q in a.cart_lines.items() if q),veto=a.checkout_blocked))
        if fn=="purchase_hold":
            decisions.append(dict(step=a.step,left=a.max_steps-a.step,result=value or "clear",
                held=sorted(i for i,q in a.cart_lines.items() if q),
                revision=a.cart_at,objective=a.pick_mode,pending=sorted(a.checkout_pending)))
    original=sys.getprofile()
    try:
        sys.setprofile(track)
        output=I["trace"](path,ep,disk,calls,clock)
    finally:
        sys.setprofile(original)
    return output,conflicts,pools,decisions


def main(archive):
    base=T["source"]()
    with TemporaryDirectory() as work:
        paths={"control":T["FORK"]/"agent_v30.py"}
        for k in ("trial","unsafe"):
            paths[k]=Path(work)/(k+".py")
            paths[k].write_text(T[k](base))
        results=[]
        for cell in sorted({k[0] for k in WATCH}):
            for _,ep,disk,calls in R["records"]("v29",archive,cell):
                key=cell,ep["task"]
                if key not in WATCH:continue
                h=G["REPLAY"][key]
                clock=h["clock"]=="provider estimate"
                calls.sort(key=lambda c:c["call"])
                output,conflicts,pools,decisions=measure(paths["control"],ep,disk,calls,clock)
                states=output.pop("states")
                assert output=={k:v for k,v in h["v29"].items() if k!="observed"}
                variants={}
                for name in ("trial","unsafe"):
                    row=I["trace"](paths[name],ep,disk,calls,clock,states)
                    row.pop("states",None)
                    if row["exact"]:assert row==output
                    variants[name]={k:row.get(k) for k in ("exact","reason","matched","prefix")}
                r=WATCH[key]
                results.append(dict(cell=cell,task=ep["task"],credit=r["correct"],event=r["event"],
                     readds=r["readd"],conflicts=conflicts,pools=pools,decisions=decisions,variants=variants))
        assert len(results)==len(WATCH)==16
        assert sum(len([t for t in r["decisions"] if t["result"]!="clear"]) for r in results)==36
        return dict(pins={k:sha256(p.read_bytes()).hexdigest() for k,p in paths.items()},rows=results)


if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1])),indent=1))
