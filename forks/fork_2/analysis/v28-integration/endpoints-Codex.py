"""Check the broader store cases for losses against the original development build."""
from hashlib import sha256
from pathlib import Path
import json,runpy,sys

HERE=Path(__file__).resolve().parent
X=runpy.run_path(str(HERE/"compact-authority-check-Codex.py"))
ok=X["successful"]
pins=json.loads((HERE/"source-Codex.json").read_bytes())["trials"]


def outcome(row):
    if isinstance(row,tuple):
        row=row[0]
    return {k:v for k,v in row.items() if k in (
        "calls","messages","contacts","steps","edits","cost","charged","charge","model_attempts",
        "attempts","receipt","paid","buy","state","cart","correct","ok","errors")}


def main(root):
    def measure(name):
        p=root/(name+".py")
        assert sha256(p.read_bytes()).hexdigest()==pins[name]["sha256"]
        return X["endpoints"](X["F"]["load"](str(p)))
    baseline,final=measure("base"),measure("combined")
    expected=json.loads((HERE/"compact-authority-check-Codex.json").read_bytes())["comparisons"]
    assert baseline.keys()==final.keys()==expected.keys()
    reports={}
    for suite,rows in final.items():
        previous=baseline[suite]
        assert previous.keys()==rows.keys() and X["digest"](rows)==expected[suite]["sha256"]
        losses,changed,more=[],[],[]
        for key,row in rows.items():
            prior=previous[key]
            if ok(prior) and not ok(row):
                losses.append(key)
            a,b=outcome(prior),outcome(row)
            if ok(prior) and a!=b:
                changed.append(dict(case=key,before=a,after=b))
            for field in ("steps","edits","cost","charged","charge","model_attempts","attempts"):
                if field in b and b[field]>a[field]:
                    more.append([key,field,a[field],b[field]])
        reports[suite]=dict(cases=len(rows),before=sum(bool(ok(v)) for v in previous.values()),
                            after=sum(bool(ok(v)) for v in rows.values()),losses=losses,
                            changed_success=changed,increases=more,
                            remaining=[k for k,v in rows.items() if not ok(v)],
                            before_digest=X["digest"](previous),after_digest=X["digest"](rows))
    return dict(control=pins["base"]["sha256"],candidate=pins["combined"]["sha256"],groups=reports)


if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1])),indent=2))
