"""Separate a permanent cart block from a payment block on unchanged endpoint oracles."""
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from functools import lru_cache
import runpy,sys,json
if hasattr(runpy,"_get_code_from_file"):
    runpy._get_code_from_file=lru_cache(None)(runpy._get_code_from_file)
HERE=Path(__file__).resolve().parent
E=runpy.run_path(str(HERE.parent/"v29-plan/endpoints-Codex.py"))
digest=lambda raw:sha256(raw).hexdigest()
original="        return 'stop' if no_edit and scope=='hold' else scope"
entry="self.held_grant or getattr(self,'cart_cancelled',False)"
def trial(file):
    text=file.read_text()
    groups=dict(mixed=E["interactions"](file))
    for k,data in E["Y"]["replay"](text).items():
        groups["terminal."+k]={i:dict(ok=r["correct"],**r) for i,r in data.items()}
    return groups
def main(root):
    sources=json.loads((root/"sources.json").read_bytes())
    original_rows=json.loads((root/"endpoints.json").read_bytes())
    folder=root/"readonly"
    folder.mkdir()
    out={}
    files={}
    for k in ("u48",sources["selected"]):
        control=(root/"arms"/(k+".py")).read_bytes()
        assert digest(control)==sources["trials"][k]["sha256"]
        text=control.decode()
        assert text.count(original)==text.count(entry)==1
        for mode,source in (
            ("unchanged",text),
            ("stop",text.replace(original,"        return 'stop' if no_edit else scope")),
            ("edit",text.replace(original,"        self.edit_rule=no_edit\n"+original).replace(entry,entry+" or getattr(self,'edit_rule',False)"))
        ):
            key=k+"-"+mode
            files[key]=file=folder/(key+".py")
            file.write_text(source)
            out[key]=dict(bytes=file.stat().st_size,sha256=digest(file.read_bytes()),panels={})
    with ProcessPoolExecutor(3) as pool:
        for name,groups in zip(files,pool.map(trial,files.values()),strict=True):
            control,mode=name.split("-")
            for group,rows in groups.items():
                source=original_rows["arms"][control][group]
                before={i:original_rows["legend"][h] for i,h in source["rows"].items()}
                rows=json.loads(json.dumps(rows))
                assert rows.keys()==before.keys()
                if mode=="unchanged":assert rows==before
                gains=[i for i,v in rows.items() if v["ok"] and not before[i]["ok"]]
                lost=[i for i,v in rows.items() if not v["ok"] and before[i]["ok"]]
                out[name]["panels"][group]=dict(cases=len(rows),clean=sum(v["ok"] for v in rows.values()),
                    gains=gains,lost=lost,errors=[i for i,v in rows.items() if not v["ok"]],
                    pay=sum(bool(v.get("unauthorized")) for v in rows.values()),
                    edits=sum(bool(v.get("forbidden_edit")) for v in rows.values()),
                    changed={i:v for i,v in rows.items() if v!=before[i]})
    return dict(limit=E["L"]["P"]["C"](1099),arms=out)
if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
