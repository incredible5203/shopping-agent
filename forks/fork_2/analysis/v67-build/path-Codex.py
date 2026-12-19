"""Trace sign-off, transaction and offer state following a real answer in the travel fixture."""
from pathlib import Path
from hashlib import sha256
import sys,json,runpy
D=Path(__file__).resolve().parent
S=runpy.run_path(str(D/"travel-Codex.py"))
T=runpy.run_path("forks/fork_2/analysis/v63-plan/trace-Codex.py")
trace=T["trace"]
trace.__globals__["METHODS"]+=("spoken","reply_holds","approval_context","total_agrees","purchase_duty_hold","order_reserve")
trace.__globals__["FIELDS"]+=("order_dialogue","cancelled_order","cart_cancelled","edit_hold","pay_term")
KEYS="""1/28/sign/merchant-data-stop 4/28/sign/failed-reply-order 4/28/sign/failed-plain-yes
4/28/sign/merchant-plain-both 1/28/sign/failed-plain-other 1/28/sign/failed-reply-cap
1/28/sign/merchant-data-later 4/28/sign/failed-data-quote 1/28/sign/failed-extra-seller
4/28/token/merchant-reply-both 1/28/sign/failed-plain-delay 4/28/sign/merchant-reply-delay
1/28/print/merchant-reply-trial 4/28/sign/failed-data-number 4/28/strict/merchant-reply-later
4/28/wrong/failed-data-yes 4/28/adapter/merchant-reply-yes 1/28/fee/failed-data-yes
4/28/stock/failed-data-yes 4/28/optional/failed-data-both 1/28/first/failed-data-delay
4/28/pending/failed-data-yes 4/28/prefilled/failed-data-yes 4/28/pack/failed-data-cap
4/28/shared/failed-data-both 4/18/shared/merchant-reply-yes 4/18/pending/merchant-reply-order
1/28/equal/failed-data-under 1/28/equal/failed-data-inclusive 4/28/above/failed-reply-atmost
4/28/below/failed-data-lessthan 1/28/number/merchant-reply-cap 4/28/sign/failed-reply-unknown
1/28/sign/failed-plain-after 4/28/sign/merchant-reply-ambiguous 4/28/sign/merchant-plain-method""".split()


def main(root):
    reports=json.loads((D/"travel-Codex.json").read_bytes())
    db={}
    for arm in ("u66","b","f","p","bf","bfp"):
        path=root/"arms"/(arm+".py")
        assert sha256(path.read_bytes()).hexdigest()==json.loads((root/"sources.json").read_bytes())["trials"][arm]["sha256"]
        pair=S["H"]["L"]["load"](str(path))
        data=reports["u66"]["changes"]|reports[arm]["changes"]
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
