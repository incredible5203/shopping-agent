"""Collect first divergent states only after checking actions against uninstrumented visits."""
from pathlib import Path
import runpy,sys,json
D=Path(__file__).resolve().parent
S=runpy.run_path(str(D/"stores-Codex.py"))
X=runpy.run_path(str(D/"audio-Codex.py"))
trace=runpy.run_path(str(S["A"]/"v63-plan/trace-Codex.py"))["trace"]
f=trace.__globals__
f["METHODS"]+=("spoken","reply_holds","approval_context","total_agrees","purchase_duty_hold","order_reserve")
f["FIELDS"]+=("cancelled_order","cart_cancelled","edit_hold")
CASES={
 "irrigation":"4/26/sign/merchant-plain-curly 1/26/sign/failed-reply-negative 1/26/sign/failed-reply-double 1/26/sign/merchant-data-correct 1/26/fee/failed-data-yes 4/26/wrong/failed-data-yes",
 "winter":"1/22/sign/failed-reply-negative 3/22/sign/failed-plain-extra 1/22/token/merchant-data-ask",
 "audio":"1/22/sign/merchant-data-late 3/22/sign/failed-plain-veto 1/22/token/merchant-data-twice 3/22/sign/merchant-reply-final 1/22/sign/failed-data-bound 3/22/sign/failed-data-alternate"
}


def main(root):
    data={}
    study=json.loads((root/"stores.json").read_bytes())["shops"]
    audio=json.loads((root/"audio.json").read_bytes())
    for arm in ("u65","n","y","cny"):
        pair=S["H"]["L"]["load"](str(root/"arms"/(arm+".py")))
        for shop,keys in CASES.items():
            db=audio if shop=="audio" else study[shop]
            base=audio["u65"]["changes"] if shop=="audio" else S["original"](shop)
            expected=base|db[arm]["changes"]
            play={"irrigation":S["I"],"winter":S["W"],"audio":X}[shop]["fixture"]()
            for key in keys.split():
                row,events=trace(pair,play,key)
                assert row==expected[key],(arm,key)
                data[arm+"/"+shop+"/"+key]=[e for e in events if e["method"] in (
                    "note_reply","spoken","reply_holds","code_gate","take_note","tell_total","approval_hold",
                    "gate","decline_now","purchase_hold","act","quiet","purchase_duty_hold","total_agrees")]
    return data


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
