"""Collect first divergent states only after checking actions against uninstrumented visits."""
from pathlib import Path
import runpy,sys,json
D=Path(__file__).resolve().parent
S=runpy.run_path(str(D/"stores-Codex.py"))
W=runpy.run_path(str(D/"winter-Codex.py"))
trace=runpy.run_path(str(S["A"]/"v63-plan/trace-Codex.py"))["trace"]
f=trace.__globals__
f["METHODS"]+=("spoken","reply_holds","approval_context","total_agrees","purchase_duty_hold","order_reserve")
f["FIELDS"]+=("cancelled_order","cart_cancelled","edit_hold")
CASES={
 "film":"1/22/sign/failed-data-later 3/22/sign/merchant-reply-ask 1/22/sign/failed-plain-yes 3/22/sign/merchant-plain-correct 1/22/sign/failed-extra-array 1/22/fee/failed-data-yes 3/22/fee/failed-data-veto 1/22/stock/failed-reply-yes 3/22/first/failed-data-thanks 1/22/shared/failed-data-veto",
 "tea":"3/22/sign/data-ask 1/22/sign/reply-reverse 3/22/token/reply-thanks 1/22/sign/data-mixed",
 "winter":"1/22/token/merchant-data-ask 3/22/custom/merchant-data-question 3/22/sign/merchant-reply-confirm 1/22/sign/failed-plain-correction 1/22/sign/failed-reply-negative 3/22/sign/failed-plain-extra 1/22/strict/merchant-data-correction 3/22/contact/merchant-data-veto 3/22/sign/merchant-plain-strong 1/22/sign/failed-other-sibling 1/22/polite/merchant-data-ask 1/22/unclosed/merchant-data-ask"
}


def main(root):
    data={}
    study=json.loads((root/"stores.json").read_bytes())["shops"]
    winter=json.loads((root/"winter.json").read_bytes())
    for arm in ("u64","v","q","vq","prefix","literal"):
        pair=S["H"]["L"]["load"](str(root/"arms"/(arm+".py")))
        for shop,keys in CASES.items():
            db=winter if shop=="winter" else study[shop]
            if arm not in db:continue
            base=winter["u64"]["changes"] if shop=="winter" else S["original"](shop)
            expected=base|db[arm]["changes"]
            play={"film":S["F"],"tea":S["T"],"winter":W}[shop]["fixture"]()
            for key in keys.split():
                match=S["F"]["fixture"](True) if "/shared/" in key else play
                row,events=trace(pair,match,key)
                assert row==expected[key],(arm,key)
                data[arm+"/"+shop+"/"+key]=[e for e in events if e["method"] in (
                    "note_reply","spoken","reply_holds","code_gate","take_note","tell_total","approval_hold",
                    "gate","decline_now","purchase_hold","act","quiet","purchase_duty_hold","total_agrees")]
    return data


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
