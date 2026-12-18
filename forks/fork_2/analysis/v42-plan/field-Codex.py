"""Cross broader approval recognition with a literal checkout check on disposable sources."""
from pathlib import Path
from hashlib import sha256
from concurrent.futures import ProcessPoolExecutor
import runpy,json,sys

HERE=Path(__file__).resolve().parent
S=runpy.run_path(str(HERE/"stores-Codex.py"))
C=S["C"]
M=runpy.run_path(str(HERE/"sources-Codex.py"))
OLD=M["OLD"]
G=runpy.run_path(str(HERE.parent/"v41-plan/signals-Codex.py"))
F=G["F"]


def trial(text,k):
    if "a" in k:text=OLD["edit"](text,"a")
    if "e" in k:
        anchor="        if not self.assignments_fit(lines):\n            return 'the held units do not cover the requested items'"
        text=M["once"](text,anchor,anchor+r"""
        if ' exactly ' in self.request.lower():
            owners=self.line_items()
            for n,need in self.needs_now():
                field,sep,val=need.partition(':')
                if sep and (field.strip()+' exactly '+val.strip()).lower() in self.request.lower() and any((field.strip(),val.strip().lower()) not in [(k,str(v).lower()) for k,v in _facts(self.detail(i)).items()] for i in lines if owners.get(i)==n):
                    return 'Check the exact product field'""")
    return text


def run(path):
    agent=F["load"](str(path))
    rows=C["play"](path)
    return rows,G["examples"](agent)


def main(root,pins,out):
    out.mkdir()
    raw=(root/"svp.py").read_bytes()
    assert sha256(raw).hexdigest()==pins["trials"]["svp"]["sha256"]
    files={}
    for k in ("plain","a","e","ae"):
        text=trial(raw.decode(),"" if k=="plain" else k)
        p=out/(k+".py")
        p.write_text(text)
        assert p.stat().st_size<900000
        files[k]=p
    results,records={},{}
    def ref(r):
        h=S["D"](r)[:20]
        assert records.setdefault(h,r)==r
        return h
    with ProcessPoolExecutor(4) as pool:
        for k,(rows,examples) in zip(files,pool.map(run,files.values())):
            if not results:base=rows
            path=files[k]
            r=results[k]=dict(bytes=path.stat().st_size,sha256=sha256(path.read_bytes()).hexdigest(),
                    delta=S["compare"](base,rows),examples=examples,**S["stats"](rows))
            r["refs"]={i:ref(row) for i,row in rows.items() if rows is base or row!=base[i]}
            print(k,r["clean"],r["orders"],len(r["delta"]["lost"]),file=sys.stderr,flush=True)
    return dict(arms=results,records=records)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1]),json.load(open(sys.argv[2])),Path(sys.argv[3])),sort_keys=True))
