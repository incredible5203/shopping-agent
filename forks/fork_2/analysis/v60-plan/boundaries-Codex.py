"""Probe the procedure predicate and classifier on an independently labelled state grid."""
from itertools import product
from pathlib import Path
from copy import deepcopy
from collections import Counter
from hashlib import sha256
import sys,json,runpy
A=Path("forks/fork_2/analysis")
I=runpy.run_path(str(A/"v59-build/independent-Codex.py"))
NOTICE=dict(when="order",step="Tell me the order total before paying.",messages=1,reply=False)
ASK=dict(when="order",step="Ask me for approval before ordering.",messages=1,reply=True)
MODES={"normal":[NOTICE,ASK],"reversed":[ASK,NOTICE],"other":[dict(NOTICE,step="Notify the supplier"),ASK],
       "choose":[dict(NOTICE,when="choose"),ASK],"extra":[NOTICE,ASK,ASK],"repeat":[NOTICE,dict(ASK,messages=2)],
       "conditional":[dict(NOTICE,conditional="price"),ASK],"later":[NOTICE,dict(ASK,conditional="stock")],
       "twice":[ASK,ASK],"single":[ASK],"empty":[]}
REPLIES=["Please don’t pay now!","Never pay.","Do not pay.","I approve this order. Please pay now.",
         'Write "Never pay." on my card. Please pay now.',"Do not pay. Actually please pay now.",
         "Please pay now if the total is at most 551 US cents.","Please do not pay the courier."]
MARKS=[("current",("one",(551,"US CENTS"))),("other",("two",(551,"US CENTS"))),
       ("cheaper",("one",(550,"US CENTS"))),("unit",("one",(551,"USD"))),("absent",None)]


def probe(path):
    cls=I["F"]["load"](str(path))[0].Loom
    ep=object.__new__(cls)
    ep.cart_mark=lambda:"one"
    ep.cart_total=lambda:(551,"US CENTS")
    ep.money_reading=lambda *a:(551,"US CENTS")
    ep.convert_money=lambda v,*a:v
    ep.duty_event=lambda p:True
    ep.cancelled_order=""
    rows={}
    for mode,(mark,told),(used,allowed),protection in product(MODES,MARKS,((2,2),(1,2),(2,3)),("none","hold","price")):
        ep.process=deepcopy(MODES[mode])
        ep.total_told=told
        ep.msg_used,ep.msg_limit=used,allowed
        ep.mandate="hold" if protection=="hold" else ""
        ep.pay_term=(551,False) if protection=="price" else None
        values=[bool(ep.reply_holds(text)) for text in REPLIES]
        rows[f"{mode}/{mark}/{used}-{allowed}/{protection}"]=values
    return rows


def main(root):
    data={}
    for arm in ("u59","flat","n","e","ne","b"):
        file=root/"arms"/(arm+".py")
        assert sha256(file.read_bytes()).hexdigest()==json.loads((root/"sources.json").read_bytes())["trials"][arm]["sha256"]
        rows=probe(file)
        if arm=="u59":base=rows
        delta={k:v for k,v in rows.items() if v!=base[k]}
        expected={"normal/current/2-2/none","reversed/current/2-2/none"}
        if arm in ("n","ne"):
            assert set(delta)==expected
            for key,vals in delta.items():assert vals==[True]*3+base[key][3:]
        if arm in ("flat","e"):assert not delta
        if arm=="b":assert set(delta)>expected
        data[arm]=dict(cases=len(rows)*len(REPLIES),changes=delta,changed=sum(a!=b for key in delta for a,b in zip(delta[key],base[key])),
                       digest=I["H"](rows))
    return data


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
