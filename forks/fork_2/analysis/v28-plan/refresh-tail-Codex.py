"""Recheck the last possible stock read against ordinary and related-product detail responses."""
from pathlib import Path
import json
import runpy
import sys
import tempfile

HERE=Path(__file__).resolve().parent
R=runpy.run_path(str(HERE/"refresh-Codex.py"))
S=R["S"]


def observe(job):
    return R["measure"](job)


def last(text):
    prior=R["trial"](text,True)
    key="or (len(ids)>1 and all(self.checkout_pending[i]=={'stock'}"
    assert prior.count(key)==1
    return prior.replace(key,key.replace("len(ids)>1","self.left()==2 and len(ids)>1"))


def main(roots):
    saved=json.loads((HERE/"refresh-Codex.json").read_bytes())
    cases=[row+[False] for row in saved["cases"]]+[row+[True] for row in saved["cases"]]
    result={}
    source=S["source"]()
    paths={"base":S["FROZEN"]}
    with tempfile.TemporaryDirectory() as work:
        for name,text in (("prior",R["trial"](source,True)),("last",last(source)),("d_last",last(S["reserve"](source,"d")[0]))):
            paths[name]=Path(work)/(name+".py")
            paths[name].write_text(text)
        for name,path in paths.items():
            agent=R["D"]["F"]["load"](str(path))
            rows=[R["probe"](agent,*case) for case in cases]
            if name in ("base","prior"):
                assert rows[:48]==saved["results"][name]["traces"]
            if name=="base":
                old=rows
            def changes(test):
                return [i for i,(before,after) in enumerate(zip(old,rows,strict=True)) if test(before,after)]
            result[name]=dict(source=S["snapshot"](path.read_text()),orders=sum(r["order"] for r in rows),
                gained=changes(lambda a,b:b["order"] and not a["order"]),lost=changes(lambda a,b:a["order"] and not b["order"]),
                added_steps=changes(lambda a,b:b["steps"]>a["steps"]),traces=rows)
        assert result["last"]["traces"]==result["d_last"]["traces"]
        assert result["last"]["gained"] and result["last"]["lost"] and min(result["last"]["lost"])>=48
        return dict(case_key=saved["case_key"]+["detail also returns related listings"],cases=cases,results=result,
                    recorded=R["replay"](paths,roots,observe))


if __name__=="__main__":
    print(json.dumps(main(list(map(Path,sys.argv[1:]))),indent=2))
