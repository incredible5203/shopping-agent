"""Index the existing task labels without assigning a cause from the label alone."""
from pathlib import Path
import runpy,json,sys
D=Path(__file__).parent
S=runpy.run_path(str(D/"stores-Codex.py"))
P=S["P"]
R=runpy.run_path(str(P/"residuals-Codex.py"))
def main(root,arm):
    stores=json.loads((root/"stores.json").read_bytes())["shops"]
    old=S["read"]("residuals")
    db={}
    for shop,records in stores.items():
        base=S["original"](shop)
        rows=base|records[arm]["changes"]
        assert S["B"]["H"](rows)==records[arm]["digest"]
        entry=R["describe"](base)
        # Compare sets first. Some original fixtures used product order.
        for error,info in entry["tags"].items():
            assert sorted(info["keys"])==sorted(old[shop]["trial"]["tags"][error]["keys"])
            info["keys"]=old[shop]["trial"]["tags"][error]["keys"]
        assert entry==old[shop]["trial"]
        db[shop]=dict(v68=entry,proposed=R["describe"](rows))
    return db
if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1]),sys.argv[2]),sort_keys=True))
