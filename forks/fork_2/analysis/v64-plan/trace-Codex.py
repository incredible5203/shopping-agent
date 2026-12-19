"""Trace selected public histories and verify the corresponding uninstrumented actions."""
from pathlib import Path
import runpy,sys,json
D=Path(__file__).resolve().parent
S=runpy.run_path(str(D/"shops-Codex.py"))
T=runpy.run_path(str(D/"tea-Codex.py"))
L=S["lib"]("trace")
trace=L["trace"]
H=S["H"]
f=trace.__globals__
f["METHODS"]+=("spoken","approval_context","total_agrees","purchase_duty_hold","order_reserve")
f["FIELDS"]+=("cancelled_order","cart_cancelled","edit_hold")
CASES={
 "gifts":"1/22/shared/nested 3/22/pack/nested 1/22/pending/nested 1/22/pause/nested 3/22/optional/nested 1/22/active/nested 3/22/reverse/thanks 1/22/changed/yes 1/22/first/nested 3/22/free/yes 1/22/printed/thanks 3/22/token/thanks",
 "answers":"1/22/signoff-author/nested 3/22/signoff-failed/nested 1/22/signoff-author/thanks 3/22/signoff-failed/yes 1/22/explicit-author/nested 1/22/active/thanks",
 "hardware":"1/22/unreported/allow 3/22/new_revision/allow 1/22/late/allow 3/22/spare/allow 3/22/pending/allow 1/22/stock/allow",
 "tea":"1/22/sign/data-thanks 3/22/sign/reply-long 1/22/token/data-thanks 1/22/sign/extra-merchant 3/22/sign/extra-failed 3/22/sign/extra-sibling 1/22/sign/reply-reverse 3/22/both/reply-thanks 1/22/printed/data-thanks 3/22/sign/data-allow 1/22/sign/reply-veto"}


def main(root):
    data={}
    shops=json.loads((root/"shops.json").read_bytes())["shops"]
    tea=json.loads((root/"tea.json").read_bytes())
    for arm in ("u63","ack64","early","active","wide"):
        pair=H["L"]["load"](str(root/"arms"/(arm+".py")))
        for shop,keys in CASES.items():
            db=tea if shop=="tea" else shops[shop]
            if arm!='u63' and arm not in db:continue
            base=tea["u63"]["changes"] if shop=="tea" else S["original"](shop)
            expected=base if arm=="u63" else base|db[arm]["changes"]
            play={"gifts":S["G"]["fixture"],"answers":S["Q"]["fixture"],"hardware":lambda:H["play"],"tea":T["fixture"]}[shop]()
            for key in keys.split():
                match=S["G"]["fixture"](True) if "/shared/" in key else play
                row,events=trace(pair,match,key)
                assert row==expected[key],(arm,key)
                # Retain state changes, the user exchange and final dispatch evidence.
                data[arm+"/"+shop+"/"+key]=[e for e in events if e["method"] in ("note_reply","spoken","code_gate","take_note","tell_total","approval_hold","gate","decline_now","purchase_hold","act","quiet")]
    return data


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
