"""Collect first divergent states only after checking actions against uninstrumented visits."""
from pathlib import Path
import runpy,sys,json
D=Path(__file__).resolve().parent
S=runpy.run_path(str(D/"stores-Codex.py"))
X=runpy.run_path(str(D/"shelves-Codex.py"))
trace=runpy.run_path(str(S["A"]/"v63-plan/trace-Codex.py"))["trace"]
f=trace.__globals__
f["METHODS"]+=("spoken","reply_holds","approval_context","total_agrees","purchase_duty_hold","order_reserve")
f["FIELDS"]+=("cancelled_order","cart_cancelled","edit_hold")
CASES={
 "travel":"1/28/sign/failed-plain-delay 4/28/sign/merchant-reply-delay 1/28/sign/failed-plain-later 4/28/sign/failed-data-after 4/28/sign/failed-data-amend 1/28/sign/failed-plain-method 1/28/sign/failed-plain-yes 4/28/sign/failed-data-ambiguous 4/28/sign/failed-data-unknown 1/28/sign/failed-extra-seller 4/28/sign/failed-extra-conflict 4/28/sign/failed-extra-outer 1/28/fee/failed-data-yes 4/28/wrong/failed-data-yes 4/28/adapter/merchant-reply-yes 4/28/stock/failed-data-yes 4/28/pending/failed-data-yes 4/28/contact/merchant-reply-delay 4/28/first/failed-data-delay",
 "kitchen":"3/24/sign/failed-reply-delay 1/24/exact/failed-plain-below_word 3/24/sign/merchant-plain-both 1/24/sign/failed-plain-restore",
 "shelves":"1/24/sign/failed-plain-restore 3/24/sign/merchant-data-wait 1/24/sign/failed-reply-short 3/24/sign/merchant-data-curly 1/24/sign/failed-plain-method 3/24/sign/failed-plain-money 1/24/token/failed-reply-wait 3/24/custom/failed-reply-curly 3/24/sign/merchant-reply-quote"
}


def main(root):
    data={}
    for arm in ("u67","q","d","qd"):
        pair=S["H"]["L"]["load"](str(root/"arms"/(arm+".py")))
        for shop,keys in CASES.items():
            play={"travel":S["T"],"kitchen":S["X"],"shelves":X}[shop]["fixture"]()
            for key in keys.split():
                key=key.replace('~',' ')
                n,h,r,k=key.split("/")
                before=play(pair,int(n),int(h),r,k)
                row,events=trace(pair,play,key)
                assert row==before,(arm,key)
                data[arm+"/"+shop+"/"+key]=dict(digest=S["B"]["H"](before),events=[e for e in events if e["method"] in (
                    "note_reply","spoken","reply_holds","code_gate","take_note","tell_total","approval_hold",
                    "gate","decline_now","purchase_hold","act","quiet","purchase_duty_hold","total_agrees","read_cart_facts","after_cart")])
    return data


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
