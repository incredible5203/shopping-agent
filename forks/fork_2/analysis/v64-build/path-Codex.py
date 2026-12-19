"""Trace sign-off, transaction and offer state following a real answer in the photo fixture."""
from pathlib import Path
from hashlib import sha256
import sys,json,runpy
D=Path(__file__).resolve().parent
S=runpy.run_path(str(D/"film-Codex.py"))
T=runpy.run_path("forks/fork_2/analysis/v63-plan/trace-Codex.py")
trace=T["trace"]
trace.__globals__["METHODS"]+=("spoken","reply_holds","approval_context","total_agrees","purchase_duty_hold","order_reserve")
trace.__globals__["FIELDS"]+=("order_dialogue","cancelled_order","cart_cancelled","edit_hold","pay_term")
KEYS="""1/22/sign/merchant-data-thanks 3/22/sign/failed-reply-noted 3/14/shared/merchant-data-noted
1/22/printed/merchant-data-noted 1/22/broken/merchant-data-noted 3/22/single/merchant-reply-noted
3/22/curly/merchant-reply-noted 1/22/token/merchant-data-noted 1/22/later/merchant-data-noted
3/22/fragment/merchant-reply-noted 1/22/sign/merchant-data-yes 3/22/sign/failed-plain-quote
1/22/sign/failed-data-later 3/22/sign/merchant-plain-later 1/22/sign/merchant-reply-ask
3/22/sign/failed-extra-array 1/22/sign/failed-extra-outer 1/22/sign/failed-extra-conflict
1/22/first/failed-data-thanks 1/22/stock/failed-data-yes 1/22/fee/failed-data-yes
3/22/fee/failed-data-veto 1/22/optional/failed-data-yes 3/22/pending/failed-data-yes
1/22/sign/failed-extra-seller 3/22/sign/failed-extra-failed 3/22/sign/failed-plain-veto""".split()


def main(root):
    reports=json.loads((D/"film-Codex.json").read_bytes())
    db={}
    for arm in ("u63","ack64","tail","clause"):
        path=root/"arms"/(arm+".py")
        assert sha256(path.read_bytes()).hexdigest()==json.loads((root/"sources.json").read_bytes())["trials"][arm]["sha256"]
        pair=S["H"]["L"]["load"](str(path))
        data=reports["u63"]["changes"]|reports[arm]["changes"]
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
