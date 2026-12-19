"""Compare real calls with uninstrumented calls and retain only the relevant transitions."""
from pathlib import Path
import runpy,sys,json
P=Path("forks/fork_2/analysis/v68-plan")
T=runpy.run_path(str(P/"trace-Codex.py"))
trace=T["trace"]
G=trace.__globals__
G["FIELDS"]+=("pay_term","notice_veto","notice_limit")
S=T["S"]
Y=runpy.run_path(str(P.parent/"v69-plan/music-Codex.py"))
W=runpy.run_path(str(P.parent/"v69-build/fountain-Codex.py"))
DATA={
 "fountain":"1/27/sign/failed-extra-shop 4/27/sign/merchant-extra-shop 1/27/sign/failed-extra-role 1/27/sign/failed-extra-author 4/27/sign/failed-extra-tagged 4/27/sign/failed-extra-real 1/27/sign/failed-extra-inner 4/27/sign/failed-extra-but 4/27/sign/failed-extra-merchant 1/27/sign/failed-extra-buyer 1/27/sign/failed-extra-relay 1/27/sign/failed-plain-time 4/27/sign/merchant-reply-tomorrow 1/27/sign/failed-data-withdraw 4/27/fee/failed-data-allow",
 "travel":"1/28/sign/failed-extra-seller 4/28/sign/failed-extra-conflict 4/28/sign/failed-plain-yes 4/28/sign/failed-data-amend 4/28/fee/failed-data-yes 4/28/stock/failed-data-yes 4/28/wrong/failed-data-yes 4/28/adapter/merchant-reply-yes 4/28/pending/failed-data-yes 4/28/first/failed-data-delay",
 "music":"1/27/sign/failed-extra-shop 4/27/sign/failed-extra-inverse 1/27/sign/failed-extra-same 4/27/sign/merchant-extra-reverse 4/27/sign/failed-extra-real 4/27/sign/merchant-extra-courier 4/27/sign/failed-extra-quoted 1/27/sign/failed-extra-double 1/27/sign/failed-extra-role 1/27/sign/failed-plain-bare 4/27/sign/merchant-reply-later 4/27/token/failed-data-later 4/27/sign/failed-data-method 4/27/fee/failed-data-allow 4/27/sign/failed-data-change"
}
FOCUS={"note_reply","spoken","reply_holds","code_gate","take_note","tell_total","approval_hold","gate",
       "decline_now","purchase_hold","act","quiet","purchase_duty_hold","total_agrees","read_cart_facts","after_cart"}
def main(root,target):
    db={}
    for arm in ("u69",target):
        pair=S["H"]["L"]["load"](str(root/"arms"/(arm+".py")))
        for store,keys in DATA.items():
            play=S["T"]["fixture"]() if store=="travel" else (Y if store=="music" else W)["play"]()
            for key in keys.split():

                n,h,r,k=key.split("/")
                raw=play(pair,int(n),int(h),r,k)
                row,events=trace(pair,play,key)
                assert raw==row
                db[arm+"/"+store+"/"+key]=dict(digest=S["B"]["H"](row),events=[e for e in events if e["method"] in FOCUS])
    return db
if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1]),sys.argv[2]),sort_keys=True))
