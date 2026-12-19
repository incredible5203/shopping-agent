"""Alternate two unrelated catalogs in one imported module and compare every operation."""
from pathlib import Path
from itertools import zip_longest
from hashlib import sha256
import sys,runpy,json
D=Path(__file__).resolve().parent
S=runpy.run_path("forks/fork_2/analysis/v67-plan/stores-Codex.py")
I=runpy.run_path(str(D/"travel-Codex.py"))


def run(root,arm):
    path=root/"arms"/(arm+".py")
    assert sha256(path.read_bytes()).hexdigest()==json.loads((root/"sources.json").read_bytes())["trials"][arm]["sha256"]
    pair=S["H"]["L"]["load"](str(path))
    travel=json.loads((D/"travel-Codex.json").read_bytes())
    lighting=json.loads((S["A"]/"v67-plan/stores-Codex.json").read_bytes())["shops"]["lighting"]
    expected={"luggage":travel["u66"]["changes"]|travel[arm]["changes"],"lighting":S["original"]("lighting")|lighting[arm]["changes"]}
    shops={"luggage":I,"lighting":S["L"]}
    play={s:[m["fixture"](),m["fixture"](True)] for s,m in shops.items()}
    keys=[]
    for group in zip_longest(*(reversed(m["cases"]()) for m in shops.values())):
        for shop,k in zip(shops,group):
            if k is None:continue
            key="/".join(map(str,k))
            assert play[shop][k[2]=="shared"](pair,*k)==expected[shop][key],(arm,shop,k)
            keys.append(shop+"/"+key)
    assert len(set(keys))==len(keys)==sum(map(len,expected.values()))
    return dict(order=S["B"]["H"](keys),count=len(keys),digests={s:S["B"]["H"](v) for s,v in expected.items()})


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps({arm:run(Path(sys.argv[1]),arm) for arm in ("u66","bfp")},sort_keys=True))
