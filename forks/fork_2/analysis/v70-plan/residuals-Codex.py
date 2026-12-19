"""Preserve overlapping errors, denominators, and case keys for both programs."""
from pathlib import Path
import runpy,json,sys
D=Path(__file__).parent
S=runpy.run_path(str(D/"stores-Codex.py"))
describe=runpy.run_path(str(S["A"]/"v68-plan/residuals-Codex.py"))["describe"]
def main(root,arm):
    stores=json.loads((root/"stores.json").read_bytes())["shops"]
    old=S["read"]("residuals")
    db={}
    for shop,records in stores.items():
        base=S["original"](shop)
        rows=base|records[arm]["changes"]
        assert S["B"]["H"](rows)==records[arm]["digest"]
        entry=describe(base)
        if shop in old:
            for error,info in entry["tags"].items():
                assert sorted(info["keys"])==sorted(old[shop]["proposed"]["tags"][error]["keys"])
                info["keys"]=old[shop]["proposed"]["tags"][error]["keys"]
            assert entry==old[shop]["proposed"]
        db[shop]=dict(v69=entry,proposed=describe(rows))
    return db
if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1]),sys.argv[2]),sort_keys=True))
