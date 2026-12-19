"""Collect first divergent states only after checking actions against uninstrumented visits."""
from pathlib import Path
import runpy,sys,json
D=Path(__file__).resolve().parent
S=runpy.run_path(str(D/"stores-Codex.py"))
X=runpy.run_path(str(D/"kitchen-Codex.py"))
trace=runpy.run_path(str(S["A"]/"v63-plan/trace-Codex.py"))["trace"]
f=trace.__globals__
f["METHODS"]+=("spoken","reply_holds","approval_context","total_agrees","purchase_duty_hold","order_reserve")
f["FIELDS"]+=("cancelled_order","cart_cancelled","edit_hold")
CASES={
 "lighting":"1/27/sign/failed-plain-alternate 4/27/sign/merchant-reply-later 4/27/sign/failed-data-other 4/27/sign/failed-data-limit 1/27/fee/failed-data-yes 4/27/wrong/failed-data-yes 4/27/adapter/merchant-reply-yes 1/27/sign/failed-extra-array 1/27/sign/failed-extra-seller 4/27/sign/failed-extra-conflict 4/27/stock/failed-data-yes 4/27/pending/failed-data-yes 1/27/sign/failed-plain-yes",
 "audio":"1/22/sign/failed-data-bound 3/22/sign/failed-data-alternate 1/22/token/merchant-data-twice 3/22/sign/merchant-reply-final",
 "kitchen":"1/24/exact/failed-plain-below_word 1/24/exact/failed-plain-at~most_word 3/24/high/failed-data-up~to_450 3/24/cheap/failed-reply-under_450 3/24/sign/merchant-plain-both 1/24/sign/failed-plain-restore 3/24/sign/failed-reply-delay 1/24/custom/failed-reply-but"
}


def main(root):
    data={}
    for arm in ("u66","b","f","p","bf","bfp"):
        pair=S["H"]["L"]["load"](str(root/"arms"/(arm+".py")))
        for shop,keys in CASES.items():
            play={"lighting":S["L"],"audio":S["X"],"kitchen":X}[shop]["fixture"]()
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
