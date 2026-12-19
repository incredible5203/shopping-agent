"""Replay a native paid wave and observe decision boundaries on an exact candidate prefix."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from pathlib import Path
import runpy,sys,json

F=Path("forks/fork_2")
A=F/"analysis"
I=runpy.run_path(str(A/"v27-paid/impact-Codex.py"))
R=I["R"]
HISTORY=json.loads((A/"v29-paid/results-Codex.json").read_bytes())["cells"]
R["PLAN"]["HISTORY"]=HISTORY
TR=runpy.run_path(str(Path(__file__).with_name("selection-Codex.py")))
PIN=TR["PIN"]
ROLES=dict(find_goods="search",contrast_products="compare",detail_product="open",put_quantity="cart",
           contact_customer="ask",trolley_contents="cart_view",submit_purchase="buy",decline="refuse")


def model_roles(rows):
    for row in rows:
        try:
            content=row["response"]["choices"][0]["message"]["content"]
            parsed=json.loads(content.strip().removeprefix("```json").removesuffix("```"))
        except (KeyError,ValueError,TypeError,AttributeError):continue
        if isinstance(parsed,dict) and isinstance(parsed.get("roles"),dict):return parsed["roles"]
    return {}


def observe(path,ep,disk,rows,provider,states):
    lib=I["LIB"]
    replay=lib["replay"]
    events=[]
    installed={}
    def wrap(helper,version,records,episode):
        cls=helper["run"].__globals__["module_for"](version).Loom
        methods={k:getattr(cls,k) for k in ("read_request","judged_check","remember_review","review_facts","check_cart")}
        context=[]
        def start(self,*args,**kw):
            out=methods["read_request"](self,*args,**kw)
            installed.update(self.roles)
            return out
        def cart(self,*args,**kw):
            context.append({})
            try:return methods["check_cart"](self,*args,**kw)
            finally:context.pop()
        def judge(self,*args,**kw):
            out=methods["judged_check"](self,*args,**kw)
            if context and isinstance(out,dict):
                vote=str(out.get("ok")).strip().lower()
                if vote in ("true","false"):context[-1]["model"]=vote=="true"
            return out
        def facts(self,*args,**kw):
            out=methods["review_facts"](self,*args,**kw)
            if context:
                context[-1]["facts"]=sorted({str(r.get("source"))+"/"+str(r.get("state")) for r in out.values()})
            return out
        def remember(self,key,ids,payable,reasons,proposed):
            out=methods["remember_review"](self,key,ids,payable,reasons,proposed)
            if context and "model" in context[-1]:
                event=context[-1].copy()
                event.update(step=self.step,payable=payable,lines=dict(self.review_quantities(ids)),
                             states=sorted({r["state"] for r in reasons}),verdict=self.verdicts.get(key))
                events.append(event)
            return out
        cls.read_request,cls.judged_check,cls.remember_review,cls.review_facts,cls.check_cart=start,judge,remember,facts,cart
        try:return replay(helper,version,records,episode)
        finally:
            for name,method in methods.items():setattr(cls,name,method)
    lib["replay"]=wrap
    try:out=I["trace"](path,ep,disk,rows,provider,states)
    finally:lib["replay"]=replay
    assert out["exact"] and out["matched"]==len(rows) and out["prefix"]==len(disk["calls"]),ep["task"]
    return installed,events


def group(job):
    path,archive,name=job
    results=[]
    for native,ep,disk,rows in R["records"]("v29",archive,name):
        rows.sort(key=lambda t:t["call"])
        for provider in (False,True):
            original=R["replay"](native,ep,disk,rows,provider)
            if original["summary"]["exact"]:break
        assert original["summary"]["exact"]
        brief=model_roles(rows)
        installed,events=observe(path,ep,disk,rows,provider,original["states"])
        observed={}
        for public,canonical in zip(disk["calls"],disk["canonical_calls"],strict=True):
            role=ROLES.get(canonical["name"])
            if role:observed.setdefault(role,set()).add(public["name"])
        roles={}
        for k,values in observed.items():
            assert len(values)==1
            mode=lambda d:"missing" if not d.get(k) else "right" if d[k] in values else "wrong"
            roles[k]=[mode(brief),mode(installed)]
        order=disk["orders"][-1] if disk["orders"] else None
        for event in events:event["linked"]=False
        if order:
            lines=Counter()
            for item in order["lines"]:lines[item["id"]]+=item["how_many"]
            # Link at most the last actual review to an adjacent order. No intervening tool call.
            if events:
                e=events[-1]
                e["linked"]=bool(e["payable"] and e["step"]+1==order["step"] and e["lines"]==lines)
        results.append(dict(cell=name,task=ep["task"],variants=disk["variants"],roles=roles,reviews=events,
                            label=ep["verdict"]["category"],correct=ep["verdict"]["correct"],purchased=bool(order),
                            requests=len(rows),actions=len(disk["calls"])))
    print("verified",name,len(results),file=sys.stderr,flush=True)
    return results


def stats(rows):
    roles,variants,pairs,linked=Counter(),Counter(),Counter(),Counter()
    for row in rows:
        for role,(raw,used) in row["roles"].items():
            roles[raw+"/"+used]+=1
            if "renamed_contract" in row["variants"]:variants[raw+"/"+used]+=1
        for event in row["reviews"]:
            k=("yes" if event["model"] else "no")+"/"+str(event["verdict"])
            pairs[k]+=1
            if event["linked"]:linked[k+"/"+row["label"]]+=1
    return dict(cases=len(rows),wins=sum(r["correct"] for r in rows),roles=roles,renamed=variants,
                votes=pairs,linked=linked,requests=sum(r["requests"] for r in rows),actions=sum(r["actions"] for r in rows))


def main(path,archive):
    digest=sha256(path.read_bytes()).hexdigest()
    raw=(F/"agent_v58.py").read_bytes()
    assert sha256(raw).hexdigest()==PIN and path.read_text()==TR["build"](raw.decode(),path.stem)
    jobs=[(path,archive,name) for name in HISTORY]
    with ProcessPoolExecutor(3) as pool:
        rows=[row for group_rows in pool.map(group,jobs) for row in group_rows]
    report=stats(rows)
    assert (report["cases"],report["wins"])==(74,51)
    return dict(sha256=digest,totals=report,by_cell={k:stats([x for x in rows if x["cell"]==k]) for k in HISTORY},episodes=rows)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(*map(Path,sys.argv[1:])),sort_keys=True))
