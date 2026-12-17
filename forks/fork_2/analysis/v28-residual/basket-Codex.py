"""Recheck potential collateral damage and three rejected interventions on integrated v28."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import itertools,json,runpy,sys

HERE=Path(__file__).resolve().parent
OLD=HERE.parent/"v28-plan"
get=lambda k:runpy.run_path(str(OLD/(k+"-Codex.py")))
C,B,T=map(get,("choice","basket","refresh-tail"))
R=T["R"]
sources=json.loads((HERE/"approval-Codex.json").read_bytes())["trials"]
sources.update(json.loads((HERE/"refine-Codex.json").read_bytes())["trials"])
cases=json.loads((OLD/"refresh-tail-Codex.json").read_bytes())["cases"]
stalls=json.loads((OLD/"basket-Codex.json").read_bytes())["branches"]["cases"]
digest=lambda value:sha256(json.dumps(value,sort_keys=True).encode()).hexdigest()


def refresh(text):
    # Reconstruct the old branch on the new line layout and verify its original context.
    before="if self.checkout_quote_pending else (self.role('offer'), self.role('open'), cart_tool)"
    assert text.count(before)==1
    return T["last"](text.replace(before,before.replace("else (","else (\n            ")))


def score(old,new,key):
    assert old.keys()==new.keys()
    return dict(cases=len(old),correct=sum(bool(v[key]) for v in new.values()),
                gain=[k for k in old if new[k][key] and not old[k][key]],
                loss=[k for k in old if old[k][key] and not new[k][key]],
                changed_wins=[k for k in old if old[k][key] and new[k]!=old[k]],
                changed={k:dict(before=old[k],after=new[k]) for k in old if old[k]!=new[k]},
                signature=digest(new))


def main(root,paid):
    detail={}
    for name in ("base","sprg","sprh","itv"):
        path=root/(name+".py")
        raw=path.read_text()
        assert sha256(raw.encode()).hexdigest()==sources[name]["sha256"]
        with TemporaryDirectory() as work:
            def sample(kind,text):
                p=Path(work)/(kind+".py")
                p.write_text(text)
                agent=C["F"]["load"](str(p))
                if kind=="choice":
                    return ({r["case"]:r for r in C["checks"](agent)},
                            {k:C["branch"](p,paid,k) for k in ("smoke-basket","K6")})
                if kind=="refresh":
                    return {str(i):R["probe"](agent,*case) for i,case in enumerate(cases)}
                return {str(case):B["challenge"](agent,*case) for case in
                        [*stalls,*itertools.product((False,True),(2,3),("stock_view",))]}
            choice,branch=sample("choice",raw)
            stock=sample("refresh",raw)
            turns=sample("turns",raw)
            if name=="base":base=(choice,branch,stock,turns)
            assert base==(choice,branch,stock,turns)
            alt,alt_branch=sample("choice",C["select"](raw))
            last=sample("refresh",refresh(raw))
            early=sample("turns",B["trial"](raw,"two"))
            row=dict(choice=score(choice,alt,"passed"),refresh=score(stock,last,"order"),
                     premature=score(turns,early,"purchased"),shelves=branch,altered_shelves=alt_branch)
            assert all(row[k]["loss"] for k in ("choice","refresh","premature"))
            detail[name]=row
    return dict(inputs={k:sources[k]["sha256"] for k in detail},same_unmodified_paths=True,
                anchor=dict(choice_wins=sum(r["passed"] for r in choice.values()),
                            stock_orders=sum(r["order"] for r in stock.values()),
                            late_orders=sum(bool(r["purchased"]) for r in turns.values())),
                stock_cases=cases,tests=detail)


if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1]),Path(sys.argv[2])),indent=2))
