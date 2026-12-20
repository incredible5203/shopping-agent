"""Keep the first purchase-duty response and a two-contact procedure separate."""
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import runpy,sys,json
from hashlib import sha256
if hasattr(runpy,"_get_code_from_file"):runpy._get_code_from_file=lru_cache(None)(runpy._get_code_from_file)
D=Path(__file__).parent
G=runpy.run_path(str(D/"inventory-Codex.py"))
first=runpy.run_path(str(G["A"]/"v51-plan/answers-Codex.py"))
two=runpy.run_path(str(G["D"]/"follow-Codex.py"))
C=G["M"]["compare"]
def test(job):
    root,arm,kind=job
    path=root/"arms"/(arm+".py")
    assert sha256(path.read_bytes()).hexdigest()==json.loads((root/"sources.json").read_bytes())["trials"][arm]["sha256"]
    sys.argv[:]=[sys.argv[0],"--duty"]
    if kind=="first":
        base=G["read"]("own")["u70"]["rows"]
        rows=first["work"](path)
    else:
        base=G["read"]("follow")[G["arm"]]
        rows=two["run"](root,arm)
    # Serialized contact histories use a two-element list for every question and answer.
    result=C(base,json.loads(json.dumps(rows)))
    if arm=="u71":assert not result["changes"]
    return kind,arm,result
def main(root,arms):
    data={}
    with ProcessPoolExecutor(4) as pool:
        for k,arm,r in pool.map(test,[(root,arm,k)for arm in arms for k in ("first","two")]):
            data.setdefault(k,{})[arm]=r
            print(k,arm,r["correct"],len(r["gain"]),len(r["loss"]),len(r["new"]),file=sys.stderr,flush=True)
    return data
if __name__=="__main__":print(json.dumps(main(Path(sys.argv[1]),sys.argv[2:]),sort_keys=True))
