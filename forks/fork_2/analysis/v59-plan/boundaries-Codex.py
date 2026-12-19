"""Probe the scope of the veto and the existing terminal schema checks separately."""
from itertools import product
from pathlib import Path
from hashlib import sha256
import runpy,sys,json

E=runpy.run_path(str(Path(__file__).with_name("outdoor-Codex.py")))
VETO=["Do not pay.","Please don't pay now!","Never pay","DON’T PAY NOW.","  Please do not pay.  "]
OTHER=["Not now.","Do not check out.","I approve this order. Please pay now.",
       "Please pay.","Do not pay if the total exceeds 1000 US cents.",
       "I won't pay.","Do not pay the courier.","Do not pay for shipping now.",
       'Print "Do not pay" on the card.',"My seller says never pay.","Do not pay later.",
       "Never pay by card.","Do not pay. Actually please pay now.","Yesterday I said do not pay.",
       "Do not pay for the spare parts.","I withdraw my approval.","Please do not pay on Friday."]
FORMATS={
 "ordinary":dict(type="string"),"bounded":dict(type="string",maxLength=16),
 "short":dict(type="string",maxLength=15),"enum":dict(type="string",enum=["okay"]),
 "structured":dict(type="string",pattern=".*"),"other":dict(type="integer")}


def probe(pair):
    cls=pair[0].Loom
    ep=object.__new__(cls)
    ep.cancelled_order=""
    ep.cart_total=lambda:(500,"US CENTS")
    ep.money_reading=lambda *a:(1000,"US CENTS")
    ep.convert_money=lambda v,*a:v
    answers={}
    for active,utterance in product((False,True),VETO+OTHER):
        ep.order_approval_steps=lambda:[{}] if active else []
        answers[f"{int(active)}/{utterance}"]=ep.reply_holds(utterance)
    output={}
    ep.rows={}
    ep.opening_block=lambda edit:False
    ep.checkout_blocked=ep.edit_hold=""
    for field,mode,shared,flag,held in product(("reason","comment"),FORMATS,(0,1,2),(None,False),("Payment refused","Payment withheld","")):
        ep.schemas={"close":dict(properties={field:FORMATS[mode]},required=[field])}
        ep.roles=dict(refuse="close",buy="close" if shared==1 else "checkout",compare="close" if shared==2 else "compare")
        ep.role=ep.roles.get
        ep.brief={"quiet_decline":flag}
        ep.held_call=held
        val=ep.quiet("close",{field:"okay"})
        output[f"{field}/{mode}/{shared}/{flag}/{held}"]=val
    return dict(answers=answers,output=output)


def main(root):
    data={}
    for arm in ("u58","flat","v","d","vd"):
        p=root/"arms"/(arm+".py")
        assert sha256(p.read_bytes()).hexdigest()==json.loads((root/"sources.json").read_bytes())["trials"][arm]["sha256"]
        pair=E["F"]["load"](str(p))
        result=probe(pair)
        if arm=="u58":baseline=result
        changes={q:{k:v for k,v in x.items() if v!=baseline[q][k]} for q,x in result.items()}
        expected={"1/"+v for v in VETO} if arm in ("vd","v") else set()
        assert set(changes["answers"])==expected and all(changes["answers"].values())
        fields={f"reason/{style}/0/None/Payment refused" for style in ("ordinary","bounded")} if arm in ("vd","d") else set()
        assert set(changes["output"])==fields and all(v=={"reason":"No order placed."} for v in changes["output"].values())
        data[arm]=result if arm=="u58" else changes
    return data


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
