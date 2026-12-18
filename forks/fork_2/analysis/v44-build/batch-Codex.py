"""The earlier store reads single actions. Resolve actual grouped detail reads and check every outcome."""
from pathlib import Path
import runpy,json,sys

HERE=Path(__file__).resolve().parent
B=runpy.run_path(str(HERE/"basket-Codex.py"))
Store=B["L"]["Shop"]


class Shop(Store):
    def respond(self,body):
        if "actions" not in body:return super().respond(body)
        group=body["actions"]
        assert len(group)==2 and all(r["name"]=="open_item" for r in group),group
        out=[]
        for r in group:
            data=super().respond({"action":r})
            assert not data["finished"] and data["observation"]
            out.append(data["observation"])
        return dict(observations=out,step=self.step,finished=False)


def checked(path):
    B["L"]["start"].__globals__["Shop"]=Shop
    raw=json.loads((HERE/"basket-Codex.json").read_bytes())["arms"]
    new=B["main"](path)["arms"]
    report={}
    for k in ("u43","ncq"):
        old={**raw["u43"]["rows"],**raw[k]["rows"]}
        rows={**new["u43"]["rows"],**new[k]["rows"]}
        assert old.keys()==rows.keys()
        changed={}
        for i,v in rows.items():
            a,b=old[i]["public"],v["public"]
            assert "None" not in b["calls"]
            assert {**a,"calls":b["calls"]}==b and old[i]["errors"]==v["errors"]
            if a!=b:
                assert a["calls"][:-3]==b["calls"][:-3]
                assert a["calls"][-1]==b["calls"][-1] in ("end_without_buying","checkout 1759")
                assert a["calls"][-3:-1]==["None","open_item"]
                assert b["calls"][-3:-1]==["open_item","open_item"]
                changed[i]=b["calls"]
        assert not new[k]["protected"] and not new[k]["added"]
        report[k]=dict(checked=len(rows),clean=new[k]["clean"],grouped=changed)
    return report


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(checked(Path(sys.argv[1])),sort_keys=True,indent=1))
