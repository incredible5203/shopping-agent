"""Trace sign-off, transaction and offer state following a real answer in the irrigation fixture."""
from pathlib import Path
from hashlib import sha256
import sys,json,runpy
D=Path(__file__).resolve().parent
S=runpy.run_path(str(D/"irrigation-Codex.py"))
T=runpy.run_path("forks/fork_2/analysis/v63-plan/trace-Codex.py")
trace=T["trace"]
trace.__globals__["METHODS"]+=("spoken","reply_holds","approval_context","total_agrees","purchase_duty_hold","order_reserve")
trace.__globals__["FIELDS"]+=("order_dialogue","cancelled_order","cart_cancelled","edit_hold","pay_term")
KEYS="""1/26/sign/merchant-data-later 4/26/sign/failed-reply-ask 4/26/sign/failed-plain-yes
4/26/sign/merchant-plain-curly 1/26/sign/failed-plain-negative 1/26/sign/failed-reply-double
1/26/sign/merchant-data-correct 4/26/sign/failed-data-quote 1/26/sign/failed-extra-array
4/26/token/merchant-reply-ask 1/26/multi/merchant-reply-long 4/26/polite/merchant-reply-long
1/26/print/merchant-reply-ask 4/26/straight/merchant-reply-long 4/26/strict/merchant-reply-correct
4/26/wrong/failed-data-yes 4/26/wrong/merchant-reply-later 1/26/fee/failed-data-yes
4/26/stock/failed-data-yes 4/26/optional/failed-data-ask 1/26/first/failed-data-ask
4/26/pending/failed-data-yes 4/26/prefilled/failed-data-yes 4/26/pack/failed-data-later
4/26/shared/failed-data-ask 4/18/shared/merchant-reply-yes 4/18/pending/merchant-reply-later""".split()


def main(root):
    reports=json.loads((D/"irrigation-Codex.json").read_bytes())
    db={}
    for arm in ("u64","v","q","vq"):
        path=root/"arms"/(arm+".py")
        assert sha256(path.read_bytes()).hexdigest()==json.loads((root/"sources.json").read_bytes())["trials"][arm]["sha256"]
        pair=S["H"]["L"]["load"](str(path))
        data=reports["u64"]["changes"]|reports[arm]["changes"]
        plays=[S["fixture"](),S["fixture"](True)]
        for key in KEYS:
            row,events=trace(pair,plays["/shared/" in key],key)
            assert row==data[key],(arm,key)
            db[arm+"/"+key]=[v for v in events if v["method"] in ("note_reply","spoken","reply_holds","code_gate",
                              "approval_hold","gate","decline_now","purchase_hold","act","quiet","tell_total")]
    return db


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
