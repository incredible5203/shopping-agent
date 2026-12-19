"""Trace sign-off, transaction and offer state following a real answer in the lighting fixture."""
from pathlib import Path
from hashlib import sha256
import sys,json,runpy
D=Path(__file__).resolve().parent
S=runpy.run_path(str(D/"lighting-Codex.py"))
T=runpy.run_path("forks/fork_2/analysis/v63-plan/trace-Codex.py")
trace=T["trace"]
trace.__globals__["METHODS"]+=("spoken","reply_holds","approval_context","total_agrees","purchase_duty_hold","order_reserve")
trace.__globals__["FIELDS"]+=("order_dialogue","cancelled_order","cart_cancelled","edit_hold","pay_term")
KEYS="""1/27/sign/merchant-data-reverse 4/27/sign/failed-reply-ask 4/27/sign/failed-plain-yes
4/27/sign/merchant-plain-no 1/27/sign/failed-plain-short 1/27/sign/failed-reply-question
1/27/sign/merchant-data-change 4/27/sign/failed-data-quote 1/27/sign/failed-extra-array
4/27/token/merchant-reply-ask 1/27/sign/failed-plain-alternate 4/27/polite/merchant-reply-question
1/27/print/merchant-reply-ask 4/27/sign/failed-data-limit 4/27/strict/merchant-reply-change
4/27/wrong/failed-data-yes 4/27/adapter/merchant-reply-yes 1/27/fee/failed-data-yes
4/27/stock/failed-data-yes 4/27/optional/failed-data-question 1/27/first/failed-data-question
4/27/pending/failed-data-yes 4/27/prefilled/failed-data-yes 4/27/pack/failed-data-reverse
4/27/shared/failed-data-question 4/18/shared/merchant-reply-yes 4/18/pending/merchant-reply-reverse""".split()


def main(root):
    reports=json.loads((D/"lighting-Codex.json").read_bytes())
    db={}
    for arm in ("u65","n","y","cny"):
        path=root/"arms"/(arm+".py")
        assert sha256(path.read_bytes()).hexdigest()==json.loads((root/"sources.json").read_bytes())["trials"][arm]["sha256"]
        pair=S["H"]["L"]["load"](str(path))
        data=reports["u65"]["changes"]|reports[arm]["changes"]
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
