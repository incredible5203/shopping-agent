"""Count the real steps left after approval under tiny tool budgets. Do not inject a contact."""
from pathlib import Path
from itertools import product
from hashlib import sha256
import sys,json,runpy
M=runpy.run_path(str(Path(__file__).with_name("bills-Codex.py")))
B=M["B"]


def main(root):
    data={}
    play=M["fixture"]()
    for arm in ("u60","qr","wce"):
        path=root/"arms"/(arm+".py")
        assert sha256(path.read_bytes()).hexdigest()==json.loads((root/"sources.json").read_bytes())["trials"][arm]["sha256"]
        pair=B["L"]["load"](str(path))
        rows={}
        for steps,label,bill in product(range(3,8),("accept","bound","short"),("live","stale")):
            row=play(pair,1,steps,"solo",label,bill)
            issued=[i for i,a in enumerate(row["actions"],1) if a[0]=="message_customer" and a[1]["text"]==B["QUESTION"]]
            rows[f"{steps}/{label}/{bill}"]=dict(row=row,remaining=steps-issued[-1] if issued else None)
        if arm=="u60":base=rows
        if arm=="wce":assert rows==base
        data[arm]=dict(digest=B["H"](rows),changes={k:v for k,v in rows.items() if arm=="u60" or v!=base[k]})
    return data


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
